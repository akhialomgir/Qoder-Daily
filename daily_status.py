"""Report only fixed status codes. Account data stays on the runner."""
import contextlib
import os
import time

import requests
import qoder_daily as daily


def classify(account):
    try:
        account["_report_login"] = True
        daily.apply_store(account)
        success, message = daily.do_checkin(account)
    except daily.LoginExpired:
        return "login"
    except Exception:
        return "unknown"
    if success:
        return "claimed"
    if message == "今日已领取":
        return "already"
    if message.startswith("签到已受理"):
        return "pending"
    if message.startswith("上游暂未给该账号下发每日积分活动"):
        return "empty"
    return "unknown"


def submit(result):
    url = os.environ["QODER_REPORT_URL"]
    key = os.environ["QODER_REPORT_KEY"]
    payload = {"result": result, "time": int(time.time()*1000)}
    for delay in (0, 5, 20):
        time.sleep(delay)
        try:
            response = requests.post(url, json=payload, headers={"Authorization": "Bearer "+key},
                                     timeout=22, allow_redirects=False)
            if response.status_code == 204:
                return True
            if 400 <= response.status_code < 500:
                break
        except requests.RequestException:
            pass
    return False


if __name__ == "__main__":
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        accounts = daily.parse_accounts(os.getenv("QODER_TOKENS", ""), "cn")
        accounts += daily.parse_accounts(os.getenv("QODER_GLOBAL_TOKENS", ""), "global")
        result = classify(accounts[0]) if len(accounts) == 1 else "unknown"
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("result="+result, file=output)
    print({"claimed":"Daily Credits increase confirmed", "already":"Already claimed today",
           "empty":"No daily offer", "pending":"::warning::Balance pending confirmation",
           "login":"Account action required", "unknown":"::warning::Daily result unavailable"}[result])
