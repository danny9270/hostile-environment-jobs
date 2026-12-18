"""Uploads the App Store screenshots in mobile/store/screenshots/ to App Store Connect.

Run by .github/workflows/store-listing.yml with the same App Store Connect API key the iPhone build uses
(ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8). It replaces the iPhone 6.9-inch screenshots of the version that is being
prepared (en-GB), and gives the yearly subscription its review screenshot (the subscribe screen) if it has none.
"""
import glob
import hashlib
import os
import sys
import time

import jwt
import requests

APP_ID = "6835042489"
SUBSCRIPTION_ID = "6835042697"  # hej_alerts_yearly
HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = sorted(glob.glob(os.path.join(HERE, "screenshots", "iphone-6.9", "*.png")))
REVIEW_SHOT = os.path.join(HERE, "screenshots", "iphone-6.9", "4-alerts.png")
API = "https://api.appstoreconnect.apple.com"


def token():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
                      os.environ["ASC_KEY_P8"], algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


S = requests.Session()
S.headers["Authorization"] = "Bearer " + token()


def call(method, path, **kw):
    r = S.request(method, API + path, timeout=60, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:800]}")
    return r.json() if r.text else {}


def upload(kind, rel_name, rel_type, rel_id, path):
    """Reserves an asset, sends its bytes in the parts Apple asks for, then marks it uploaded."""
    data = open(path, "rb").read()
    res = call("POST", f"/v1/{kind}", json={"data": {"type": kind, "attributes": {"fileName": os.path.basename(path), "fileSize": len(data)},
               "relationships": {rel_name: {"data": {"type": rel_type, "id": rel_id}}}}})["data"]
    for op in res["attributes"]["uploadOperations"]:
        part = data[op["offset"]:op["offset"] + op["length"]]
        r = requests.request(op["method"], op["url"], data=part, timeout=120,
                             headers={h["name"]: h["value"] for h in op.get("requestHeaders", [])})
        r.raise_for_status()
    call("PATCH", f"/v1/{kind}/{res['id']}", json={"data": {"type": kind, "id": res["id"],
         "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
    print("uploaded", os.path.basename(path), "as", kind, res["id"])
    return res["id"]


def main():
    versions = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions", params={"filter[platform]": "IOS", "limit": 20})["data"]
    editable = [v for v in versions if v["attributes"]["appStoreState"] in ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED")]
    if not editable:
        sys.exit("No version is being prepared, so there's nowhere to put screenshots.")
    version = editable[0]
    print("version", version["attributes"]["versionString"], version["attributes"]["appStoreState"])
    locs = call("GET", f"/v1/appStoreVersions/{version['id']}/appStoreVersionLocalizations")["data"]
    for loc in locs:
        sets = call("GET", f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets")["data"]
        shot_set = next((s for s in sets if s["attributes"]["screenshotDisplayType"] in ("APP_IPHONE_69", "APP_IPHONE_67")), None)
        if not shot_set:
            for display in ("APP_IPHONE_67", "APP_IPHONE_69"):
                try:
                    shot_set = call("POST", "/v1/appScreenshotSets", json={"data": {"type": "appScreenshotSets", "attributes": {"screenshotDisplayType": display},
                                    "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"]}}}}})["data"]
                    break
                except RuntimeError as err:
                    print("couldn't make a", display, "set:", err)
        if not shot_set:
            sys.exit("Couldn't make a screenshot set.")
        print(loc["attributes"]["locale"], "set", shot_set["attributes"]["screenshotDisplayType"])
        for old in call("GET", f"/v1/appScreenshotSets/{shot_set['id']}/appScreenshots")["data"]:
            call("DELETE", f"/v1/appScreenshots/{old['id']}")
        for path in SHOTS:
            upload("appScreenshots", "appScreenshotSet", "appScreenshotSets", shot_set["id"], path)

    try:
        have = call("GET", f"/v1/subscriptions/{SUBSCRIPTION_ID}/appStoreReviewScreenshot").get("data")
    except RuntimeError as err:
        print("subscription review screenshot check:", err)
        have = None
    if not have:
        upload("subscriptionAppStoreReviewScreenshots", "subscription", "subscriptions", SUBSCRIPTION_ID, REVIEW_SHOT)
    else:
        print("subscription already has a review screenshot")


if __name__ == "__main__":
    main()
