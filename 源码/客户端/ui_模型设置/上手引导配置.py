'宿主和浏览器共用的页面引导选项'
from __future__ import annotations
from ...工具.值 import 解析数据类,字段
from .异常 import 模型设置错误

__all__=['引导选项','配置']


@解析数据类(错误=模型设置错误)
class 引导选项:
    '页面引导开关。缺省开启凭据引导'
    凭据引导:bool=字段(键名='credentialOnboarding',默认值=True)

    @classmethod
    def 从原始(类,原始:object)->引导选项:
        '校验 cordis 交来的原始配置。不是对象或字段类型不对就抛'
        if 原始 is None:
            return 类()
        if type(原始) is 类:
            return 原始
        if type(原始) is not dict:
            raise 模型设置错误('页面引导选项必须是对象')
        if 'credentialOnboarding' not in 原始:
            return 类()
        开关=原始['credentialOnboarding']
        if type(开关) is not bool:
            raise 模型设置错误('credentialOnboarding 必须是布尔值')
        return 类.解析({'credentialOnboarding':开关})


class 引导选项工厂:
    'cordis Config 入口的包装'

    @staticmethod
    def 配置(原始:object=None)->引导选项:
        'cordis 的 Config 入口。原始配置只在这里读一次'
        return 引导选项.从原始(原始)


配置=引导选项工厂.配置#插件类的 Config 槽按这个名字取
