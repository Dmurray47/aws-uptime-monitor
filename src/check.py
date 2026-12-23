import datetime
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


def get_previous_up(url):
    """Last saved status: True, False, or None if unknown."""
    table = os.environ.get("TABLE_NAME")
    if not table:
        return None
    try:
        import boto3  # already available inside Lambda
        item = boto3.client("dynamodb").get_item(
            TableName=table, Key={"url": {"S": url}}
        ).get("Item")
        return item["up"]["BOOL"] if item else None
    except Exception as error:
        print(f"could not read status for {url}: {error}")
        return None


def save_status(result):
    """Remember this check for next time."""
    table = os.environ.get("TABLE_NAME")
    if not table:
        return
    try:
        import boto3
        boto3.client("dynamodb").put_item(
            TableName=table,
            Item={
                "url": {"S": result["url"]},
                "up": {"BOOL": result["up"]},
                "ms": {"N": str(result["ms"])},
                "checked_at": {"S": datetime.datetime.now(datetime.timezone.utc).isoformat()},
            },
        )
    except Exception as error:
        print(f"could not save status for {result['url']}: {error}")


def send_email(subject, lines):
    """Publish one message to the alert topic. Returns True if sent."""
    topic_arn = os.environ.get("SNS_TOPIC_ARN")
    if not topic_arn or not lines:
        return False
    import boto3
    boto3.client("sns").publish(
        TopicArn=topic_arn,
        Subject=subject,
        Message="\n".join(lines),
    )
    return True


def lambda_handler(event, context):
    """The entry point AWS calls on every scheduled run."""
    raw = os.environ.get("SITES", "https://example.com,https://github.com")
    sites = [s.strip() for s in raw.split(",") if s.strip()]

    results = [check_site(site) for site in sites]
    newly_down = []
    recovered = []

    for result in results:
        print(json.dumps(result))   # shows up in CloudWatch logs
        previous = get_previous_up(result["url"])
        if not result["up"] and previous is not False:
            newly_down.append(result)       # just went down (or status unknown)
        if result["up"] and previous is False:
            recovered.append(result)        # was down, now back up
        save_status(result)

    alerted = send_email(
        f"ALERT: {len(newly_down)} site(s) down",
        [f"- {r['url']}: {r['error'] or r['status']}" for r in newly_down],
    )
    recovery_sent = send_email(
        f"RECOVERED: {len(recovered)} site(s) back up",
        [f"- {r['url']} is back up ({r['ms']} ms)" for r in recovered],
    )

    return {
        "checked": len(results),
        "down": len([r for r in results if not r["up"]]),
        "alerted": alerted,
        "recovered": recovery_sent,
        "results": results,
    }


if __name__ == "__main__":
    # Local test: python src/check.py
    for result in lambda_handler({}, None)["results"]:
        print(result)
