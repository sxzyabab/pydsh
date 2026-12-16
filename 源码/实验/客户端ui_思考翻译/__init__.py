'对展示中的思考内容做机器翻译'
from ...依赖.工具 import 未传参#配置缺省哨兵
from ...依赖.cordis import 服务
from ..机器翻译 import 翻译错误,翻译会话未激活
from ..机器翻译 import 读取易失
from .偏好 import 提供方偏好,语言偏好模式
from . import 偏好
from . import 客户端插件,翻译,思考正文,思考设置,偏好表单,样式_思考翻译

__all__=['思考翻译控制器','配置','偏好','客户端插件','翻译','思考正文','思考设置','偏好表单']

class 配置模式:
    '思考翻译提供方与目标语言'
    def 校验数据(自身,数据=未传参):
        '缺省展开成 bing 与 auto，并核对当前明文'
        if 数据 is 未传参 or 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise ValueError('思考翻译配置必须是对象')
        if 'provider' not in 数据 or 数据['provider'] is None:
            提供方='bing'
        else:
            提供方=数据['provider']#原单元格或明文
        if 读取易失(提供方) not in 提供方偏好:
            raise ValueError('翻译提供方必须是 bing、google、deepseek-account 或 deepseek-official')
        if 'targetLanguage' not in 数据 or 数据['targetLanguage'] is None:
            语言='auto'#缺省跟随界面
        else:
            语言=数据['targetLanguage']
        明文语言=读取易失(语言)
        if not isinstance(明文语言,str) or 语言偏好模式.fullmatch(明文语言) is None:
            raise ValueError('目标语言必须是 auto 或语言代码')
        return {'provider':提供方,'targetLanguage':语言}#易失单元格原样保留


配置=配置模式()#加载器 Config


class 思考翻译控制器(服务):
    '可选的思考翻译把会话存储交给 translator'
    依赖=['translator','sessionController']#宿主要等的服务
    Config=配置#框架槽

    def __init__(自身,上下文,配置值=None):
        '登记 cotTranslation，并关掉 settings 自动写入'
        super().__init__(上下文,'cotTranslation')
        自身.上下文=上下文
        自身.配置=配置.校验数据(配置值)

        def 关闭设置自动(设置上下文,子配置=None):
            '本纤程关闭 settings 自动写入'
            def 挂配置():
                '把 auto 为假绑到本插件纤程'
                return 设置上下文.settings.configure({'auto':False},上下文.纤程)
            设置上下文.副作用(挂配置)#随 settings 纤程
        上下文.依赖启动(['settings'],关闭设置自动)

    def limits(自身,signal=None):
        '读已接受偏好和请求上限，不发送文本'
        #signal 只是上游方法参数名，本仓库没有可传的取消令牌。
        #不伪造取消对象；缺省 None 表示这次读取不取消。
        可用=自身.上下文.translator.可用提供方()
#读完再看一次
        return {
            'maxTextChars':自身.上下文.translator.最大文本字符,#单次 UTF-16 上限
            'preferences':{
                'provider':读取易失(自身.配置['provider']),#已接受提供方
                'targetLanguage':读取易失(自身.配置['targetLanguage']),#已接受语言
            },
            'availableProviders':可用,#当前合格路由
        }

    def translate(自身,request,signal=None):
        '按读者所选提供方翻译一段展示文本'
        try:
            规格=自身.解析所选(request)
            try:
                return 自身.上下文.translator.翻译(规格)
            except 翻译错误 as 错误:
                if not isinstance(错误,翻译会话未激活) or 规格.get('sessionId') is None:
                    raise#不是未激活，或没有会话
            结果=自身.上下文.sessionController.resolveAgent(规格['sessionId'])#普通激活
            if isinstance(结果,dict) and 'error' in 结果:
                raise 结果['error']#激活拒绝
            return 自身.上下文.translator.翻译(自身.解析所选(规格))#按当前偏好再译一次
        except Exception:
            raise RuntimeError('翻译失败 (cotTranslation/failed)')#不含原文和提供方响应

    def 解析所选(自身,请求):
        '请求必须使用已接受的提供方和显式目标语言'
        接受的提供方=读取易失(自身.配置['provider'])
        if 请求.get('provider') is None:
            提供方=接受的提供方
        else:
            提供方=请求['provider']
        if 提供方!=接受的提供方:
            raise RuntimeError('没有选中翻译提供方')
        目标语言=读取易失(自身.配置['targetLanguage'])
        if 目标语言!='auto' and 请求.get('targetLanguage')!=目标语言:
            raise RuntimeError('没有选中翻译语言')
        请求体=dict(请求)#留给 translator 解析
        请求体['provider']=提供方
        return 自身.上下文.translator.解析(请求体)#补源语言，不发送文本

default=思考翻译控制器#加载器只读 default
