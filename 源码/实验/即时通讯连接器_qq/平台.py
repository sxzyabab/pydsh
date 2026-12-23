'qq 平台登记：把 qq 交给连接器，附上扫码绑定、凭据检查与用户头像'
from __future__ import annotations
import json
from urllib.error import HTTPError,URLError
from urllib.parse import quote
from urllib.request import Request,urlopen
from .异常 import 即时通讯连接器qq错误
from .绑定 import 绑定机器人,系统等待,提交者
from .选项 import 解析选项
from .就绪 import 检查应用,就绪请求

__all__=['平台标识','适配器服务名','http提交者','等待者','qq平台登记','用户头像地址','默认请求超时毫秒']

平台标识='qq'
适配器服务名='imAdapterQq'
默认请求超时毫秒=30000


class http提交者(提交者):
    'JSON POST。不论 HTTP 状态都交回解码后的体'

    def __init__(自身,超时毫秒:int|float):
        '记下单次请求的时限'
        自身.超时毫秒=超时毫秒

    def 提交(自身,地址:str,数据:dict,超时毫秒:int|float|None=None)->object:
        '发一份 JSON 并解码回答'
        时限=自身.超时毫秒 if 超时毫秒 is None else 超时毫秒
        体=json.dumps(数据,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        请求=Request(地址,data=体,headers={'content-type':'application/json; charset=utf-8'},method='POST')
        try:
            响应=urlopen(请求,timeout=时限/1000.0)
            原始=响应.read()
            响应.close()
        except HTTPError as 错误:
            #平台用它自己的状态码报错，体里才是原因
            原始=错误.read()
            错误.close()
        except URLError as 错误:
            raise 即时通讯连接器qq错误(f'QQ 接口 {地址} 请求失败：{错误.reason}') from None
        try:
            return json.loads(原始.decode('utf-8','replace'))
        except (UnicodeError,ValueError):
            raise 即时通讯连接器qq错误(f'QQ 接口 {地址} 的响应不是 JSON') from None


class 等待者(系统等待):
    '系统定时器'

    def 等待(自身,毫秒:int|float):
        '在调用线程上等一段。等的是人扫码，等待期间不需要别的线程干活'
        import threading
        threading.Event().wait(毫秒/1000.0)


def 用户头像地址(应用标识:str,用户标识:str)->str:
    '一个 QQ 用户在该机器人应用眼里的头像：平台按应用 id 与该应用下的 openid 提供，100 像素'
    return ('https://thirdqq.qlogo.cn/qqapp/'+quote(应用标识,safe='')+'/'
        +quote(用户标识,safe='')+'/100')


class 选项模式:
    'QQ 机器人选项'

    def 校验数据(自身,数据:object=None)->dict:
        '补默认值并校验'
        return 解析选项(数据)


def 撒托里标识(应用标识:str)->str:
    '一个 QQ 应用在 satori 里的机器人标识'
    return 'qq:'+应用标识


def qq平台登记(提交:object,适配器:object,等待:object=None,超时毫秒:int|float=默认请求超时毫秒)->dict:
    'QQ 平台交给连接器的登记。适配器是平台适配器插件对象，一个机器人跑它的一个实例'
    时钟=等待者() if 等待 is None else 等待

    def 适配器配置(机器人:dict,选项:dict,密钥:str)->dict:
        '一个机器人对应的适配器配置；其余项保留适配器默认值'
        return {
            'appId':机器人['appId'],
            'secret':密钥,
            'sandbox':选项['sandbox'],
            'markdown':选项['markdown'],
            'keyboard':选项['keyboard'],
            'stream':选项['stream'],
        }

    def 开通(会话:dict)->dict:
        '让人类扫码绑定一个机器人，再把凭据交回'

        def 通告页(地址:str):
            '绑定页的提示：地址就是页面本身'
            会话['notify']({'message':'用手机 QQ 扫这个二维码，或者在手机上打开链接，绑定机器人。','url':地址})

        已绑=绑定机器人(提交,时钟,通告页,超时毫秒)
        return {'appId':已绑['appId'],'secret':已绑['secret'],'owner':已绑.get('openId')}

    def 检查(机器人:dict,选项:dict,密钥:str)->dict:
        '查看平台是否认这份凭据'
        return 检查应用(就绪请求(机器人['appId'],密钥,提交,超时毫秒))

    def 头像(机器人:dict,用户标识:str)->str:
        '机器人的应用看这个用户时的头像'
        return 用户头像地址(机器人['appId'],用户标识)

    return {
        'id':平台标识,
        'options':选项模式(),
        'adapter':适配器,
        'satoriId':撒托里标识,
        'adapterConfig':适配器配置,
        'provision':开通,
        'check':检查,
        'userAvatar':头像,
    }
