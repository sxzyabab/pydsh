'飞书平台登记：把 lark 交给连接器，附上应用登记、就绪检查与开通对话'
from __future__ import annotations
from .异常 import 即时通讯连接器飞书错误
from .清单 import 解析选项,请求项
from .登记 import 登记应用,系统等待
from .就绪 import 检查应用,就绪请求

__all__=['平台标识','飞书平台登记','默认请求超时毫秒','选项模式','适配器服务名']

平台标识='lark'
默认请求超时毫秒=30000
适配器服务名='imAdapterLark'


class 选项模式:
    '飞书机器人选项'

    def 校验数据(自身,数据:object=None)->dict:
        '补默认值并校验'
        return 解析选项(数据)


def 撒托里标识(应用标识:str)->str:
    '一个飞书应用在 satori 里的机器人标识'
    return 'lark:'+应用标识


def 飞书平台登记(传输:object,适配器:object,等待:object=None,超时毫秒:int|float=默认请求超时毫秒)->dict:
    '''飞书平台交给连接器的登记。

    适配器是平台适配器插件对象，一个机器人跑它的一个实例；它由厂商适配器包提供，
    连接器只按 satoriId 与 adapterConfig 使用它。
    '''
    时钟=系统等待() if 等待 is None else 等待

    def 适配器配置(机器人:dict,选项:dict,密钥:str)->dict:
        '一个机器人对应的适配器配置；其余项保留适配器默认值'
        配置={
            'platform':选项['platform'],
            'appId':机器人['appId'],
            'appSecret':密钥,
            'cardStreaming':选项['cardStreaming'],
            'callbacks':选项['callbacks'],
        }
        if 选项.get('allowAtAll') is not None:
            配置['allowAtAll']=选项['allowAtAll']
        return 配置

    def 开通(会话:dict)->dict:
        '让人类扫一次码创建一个应用，再把它的凭据交回'

        def 通告页(页:dict):
            '开通页的提示：页面地址与用户码'
            会话['notify']({
                'message':'用飞书或 Lark 应用扫这个二维码，或者打开链接，创建机器人应用。',
                'url':页['url'],
                'code':页['userCode'],
            })

        应用=登记应用({
            'platform':会话['options']['platform'],
            'name':会话['label'],
            'items':请求项(会话['options']),
            'post':传输,
            'clock':时钟,
            'timeoutMs':超时毫秒,
            'onPage':通告页,
        })
        return {
            'appId':应用['appId'],
            'secret':应用['secret'],
            'owner':应用.get('openId'),
            'options':{'platform':应用['platform']},
        }

    def 检查(机器人:dict,选项:dict,密钥:str)->dict:
        '查看应用是否已经配好'
        return 检查应用(就绪请求(机器人['appId'],密钥,选项,传输,超时毫秒))

    return {
        'id':平台标识,
        'options':选项模式(),
        'adapter':适配器,
        'satoriId':撒托里标识,
        'adapterConfig':适配器配置,
        'provision':开通,
        'check':检查,
    }
