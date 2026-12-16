'宿主和浏览器共用的页面引导选项'
from .异常 import 模型设置错误

__all__=['配置','上手引导配置全局键']

上手引导配置全局键='__DSH_MODELS_ONBOARDING__'

def 配置(原始=None):
    '校验页面引导选项。缺省开启凭据引导'
    if 原始 is None:
        原始={}
    if type(原始) is not dict:
        raise 模型设置错误('onboarding config must be an object')
    if 'credentialOnboarding' in 原始:
        开关=原始['credentialOnboarding']
        if type(开关) is not bool:
            raise 模型设置错误('credentialOnboarding must be a boolean')
    else:
        开关=True
    return {'credentialOnboarding':开关}

