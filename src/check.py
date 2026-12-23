import json
import os
import ssl
import time
import urllib.request
import urllib.error

try:
    import certifi
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CONTEXT = ssl.create_default_context()


def check_site(url):
    """Visit a website once and report what happened."""
    start = time.time()
    error_message = None
    try:
        with urllib.request.urlopen(url, timeout=10, context=SSL_CONTEXT) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code          # the site answered, but with an error code
        error_message = f"HTTP {error.code}"
    except Exception as error:
        status = None                # no answer at all
        error_message = f"{type(error).__name__}: {error}"

    elapsed_ms = round((time.time() - start) * 1000)
    is_up = status is not None and 200 <= status < 400

    return {
        "url": url,
        "status": status,
        "ms": elapsed_ms,
        "up": is_up,
        "error": error_message,
    }


def lambda_handler(event, context):
    """The entry point AWS calls on every scheduled run."""
    raw = os.environ.get("SITES", "https://example.com,https://github.com")
    sites = [s.strip() for s in raw.split(",") if s.strip()]

    results = [check_site(site) for site in sites]
    for result in results:
        print(json.dumps(result))   # shows up in CloudWatch logs

    down = [r for r in results if not r["up"]]
    return {"checked": len(results), "down": len(down), "results": results}


if __name__ == "__main__":
    # Local test: python src/check.py
    for result in lambda_handler({}, None)["results"]:
        print(result)