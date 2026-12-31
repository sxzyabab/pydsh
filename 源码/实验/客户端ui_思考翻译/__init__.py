'对展示中的思考内容做机器翻译'
from __future__ import annotations
lazy from typing import Any
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...依赖.cordis import 服务#服务基类
lazy from ...配置.配置 import 页面策略
lazy from ..机器翻译 import 翻译错误,翻译会话未激活,翻译工具#翻译失败类型与文本工具
lazy from .偏好 import 翻译偏好#已接受提供方与目标语言
lazy from .翻译 import 翻译请求#一次翻译请求的值对象
lazy from . import (
    偏好,
    偏好表单,
    客户端插件,
    思考正文,
    思考设置,
    翻译,
    样式_思考翻译,
)#本包全部模块，一个不漏

__all__=['思考翻译控制器','思考翻译配置']


class 思考翻译配置(BaseModel):
    '提供方与目标语言的原样来源，可能是指向实时设置的易失单元格'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True,arbitrary_types_allowed=True)
    提供方:Any=Field('bing',alias='provider',description='翻译提供方，可指向实时设置')
    目标语言:Any=Field('auto',alias='targetLanguage',description='目标语言，auto 跟随界面')

    @field_validator('提供方')
    @classmethod
    def 核对提供方(类,待验:object)->object:
        '读一次当前明文再核对；易失单元格原样保留'
        if not 翻译偏好.是合法提供方(翻译工具.读取易失(待验)):
            raise ValueError('翻译提供方必须是 bing、google、deepseek-account 或 deepseek-official')
        return 待验

    @field_validator('目标语言')
    @classmethod
    def 核对语言(类,待验:object)->object:
        '读一次当前明文再核对；易失单元格原样保留'
        if not 翻译偏好.是合法语言(翻译工具.读取易失(待验)):
            raise ValueError('目标语言必须是 auto 或语言代码')
        return 待验

    def 读偏好(自身):
        '按当前明文读出已接受的提供方与目标语言'
        return 翻译偏好(提供方=翻译工具.读取易失(自身.提供方),目标语言=翻译工具.读取易失(自身.目标语言))


class 思考翻译控制器(服务):
    '可选的思考翻译把会话存储交给 translator'
    依赖=['translator','sessionController']#宿主要等的服务
    Config=思考翻译配置#框架槽

    def __init__(自身,上下文,配置值:思考翻译配置):
        '登记 cotTranslation，并关掉 settings 自动写入'
        super().__init__(上下文,'cotTranslation')
        自身.上下文=上下文
        自身.配置=配置值#加载器已用 配置 模式校验成值对象
        def 关闭设置自动(设置上下文,子配置=None):
            '本纤程关闭 settings 自动写入'
            def 挂配置():
                '把 auto 为假绑到本插件纤程'
                return 设置上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            设置上下文.副作用(挂配置)#随 settings 纤程
        上下文.依赖启动(['settings'],关闭设置自动)

    def limits(自身,signal=None):
        '读已接受偏好和请求上限，不发送文本'
        #signal 只是上游方法参数名，本仓库没有可传的取消令牌。
        #不伪造取消对象；缺省 None 表示这次读取不取消。
        可用=自身.上下文.translator.可用提供方()
        return {'maxTextChars':自身.上下文.translator.最大文本字符,#单次 UTF-16 上限
            'preferences':自身.配置.读偏好().转字典(),#已接受提供方与目标语言
            'availableProviders':可用}#当前合格路由

    def translate(自身,request,signal=None):
        '按读者所选提供方翻译一段展示文本'
        try:
            已校验请求=翻译请求.解析(request)
            规格=自身.解析所选(已校验请求)
            try:
                return 自身.上下文.translator.翻译(规格)
            except 翻译错误 as 错误:
                if not isinstance(错误,翻译会话未激活) or 已校验请求.会话标识 is None:
                    raise#不是未激活，或没有会话
            结果=自身.上下文.sessionController.解析智能体(已校验请求.会话标识)#普通激活
            if isinstance(结果,dict) and 'error' in 结果:
                raise 结果['error']#激活拒绝
            return 自身.上下文.translator.翻译(自身.解析所选(已校验请求))#按当前偏好再译一次
        except Exception:
            raise RuntimeError('翻译失败 (cotTranslation/failed)')#不含原文和提供方响应

    def 解析所选(自身,请求):
        '请求必须使用已接受的提供方和显式目标语言'
        偏好=自身.配置.读偏好()
        if 请求.提供方 is None:
            提供方=偏好.提供方
        else:
            提供方=请求.提供方
        if 提供方!=偏好.提供方:
            raise RuntimeError('没有选中翻译提供方')
        if not 偏好.接受目标语言(请求.目标语言):
            raise RuntimeError('没有选中翻译语言')
        return 自身.上下文.translator.解析(请求.转解析输入(提供方))#补源语言，交回只读规格


default=思考翻译控制器#加载器只读 default
