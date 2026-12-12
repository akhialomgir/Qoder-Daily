import unittest
from unittest.mock import Mock, patch
import daily_status as status
import qoder_daily as daily


class StatusTests(unittest.TestCase):
    def test_status(self):
        for message, expected in [("今日已领取","already"), ("上游暂未给该账号下发每日积分活动","empty"),
                                  ("签到已受理，额度回读待确认","pending"), ("请求异常","unknown"),
                                  ("额度已耗尽","unknown")]:
            with patch.object(daily,"apply_store"), patch.object(daily,"do_checkin",return_value=(False,message)):
                self.assertEqual(status.classify({}),expected)

    def test_expired(self):
        for http, data, expected in [(401,{},"login"),(403,{"code":112},"unknown"),
                                     (403,{},"unknown"),(429,{},"unknown"),(200,{"code":105},"login")]:
            response=Mock(status_code=http, text="")
            response.json.return_value=data
            with patch.object(daily,"apply_store"), patch.object(daily,"daily_before_reset",return_value=False), \
                 patch.object(daily,"fetch_campaigns",return_value=(response,None)):
                self.assertEqual(status.classify({"access":"fake"}),expected)

    def test_refresh_rejection(self):
        for http, text, expected in [(400,"invalid_grant",daily.LoginExpired),(401,"",daily.LoginExpired),
                                     (403,"pricingUrl",RuntimeError),(503,"",RuntimeError)]:
            response=Mock(status_code=http,text=text)
            response.json.return_value={}
            with patch.object(daily,"request",return_value=response), self.assertRaises(RuntimeError) as error:
                daily.refresh_account({"access":"fake","refresh":"fake","base":"https://example.org"})
            self.assertIs(type(error.exception),expected)
