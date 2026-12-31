'飞书与 Lark 应用登记：人类扫码创建新应用时跑的设备流，与官方 SDK 和 CLI 一致'
from __future__ import annotations
lazy import threading
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from .清单 import 平台主机表

__all__=['登记来源','登记选项','提交者','等待者','系统等待','登记协议工具','登记路径','默认间隔秒','默认过期秒','最长间隔毫秒']

登记来源='deepseek-harness'
登记路径='/oauth/v1/app/registration'
默认间隔秒=5
默认过期秒=600
最长间隔毫秒=60000


class 提交者:
    '一条登记请求的表单 POST。不论 HTTP 状态都交回解码后的 JSON 体'

    def 提交(自身,地址:str,表单:dict,超时毫秒:int|float)->object:
        '发一份表单'
        raise NotImplementedError('提交者.提交')


class 等待者:
    '轮询之间的等待'

    def 现在(自身)->int|float:
        '当前纪元毫秒'
        raise NotImplementedError('等待者.现在')

    def 等待(自身,毫秒:int|float):
        '等一段时间'
        raise NotImplementedError('等待者.等待')


class 系统等待(等待者):
    '系统时钟与定时器'

    def 现在(自身)->int|float:
        '当前纪元毫秒'
        return 当前毫秒()

    def 等待(自身,毫秒:int|float):
        '在调用线程上睡一段。等的是人扫码，不需要别的线程在等待期间干活'
        threading.Event().wait(毫秒/1000.0)


def 登记选项(平台:str,名称:str,项:dict,提交:object,等待:object,通告页:object)->dict:
    '一次登记需要的全部输入'
    return {
        'platform':平台,
        'name':名称,
        'items':项,
        'post':提交,
        'clock':等待,
        'onPage':通告页,
    }


class 登记协议工具:
    '飞书应用登记协议里的端点、品牌与正数'
    @staticmethod
    def 端点(平台:str)->str:
        '某个产品账号主机下的登记端点'
        return 平台主机表[平台]['accounts']+登记路径

    @staticmethod
    def 品牌之(值:object)->str|None:
        '租户品牌只认这两个'
        if 值 in ('feishu','lark'):
            return 值
        return None

    @staticmethod
    def 正数之(值:object,缺省:int|float)->int|float:
        '协议给出的正数，否则用缺省'
        if isinstance(值,(int,float)) and not isinstance(值,bool) and 值>0:
            return 值
        return 缺省
