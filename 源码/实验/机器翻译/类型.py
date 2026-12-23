'机器翻译共用的只读值类型与值处理工具'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...内核.会话 import 会话词表工具
from ...工具.值 import 解析数据类,字段
from .异常 import 翻译错误

__all__=['翻译配置','翻译请求','谷歌翻译规格','必应翻译规格','深求账号翻译规格','深求官方翻译规格','翻译身份','翻译结果记录','匿名请求报文','翻译工具']


@数据类(frozen=True)
class 翻译配置:
    '规范化后的机器翻译路由与上限'
    提供方:str
    谷歌端点:str
    必应端点:str
    超时毫秒:int
    最大文本字符:int
    最大响应字节:int
    深求超时毫秒:int
    深求最大输出令牌:int

    def 获取匿名端点(自身,规格:object)->str:
        '按匿名规格的提供方选出对应配置端点'
        if isinstance(规格,谷歌翻译规格):
            return 自身.谷歌端点
        if isinstance(规格,必应翻译规格):
            return 自身.必应端点
        raise ValueError('匿名翻译只接受谷歌或必应规格')


@解析数据类(错误=ValueError)
class 翻译请求:
    '服务调用方提交的待翻译文本与可选路由'
    文本:str=字段(键名='text')
    目标语言:str=字段(键名='targetLanguage')
    源语言:str|None=字段(键名='sourceLanguage',默认值=None)
    提供方:str|None=字段(键名='provider',默认值=None)
    会话标识:str|None=字段(键名='sessionId',默认值=None)

    def 解析规格(自身,配置:翻译配置)->object:
        '补提供方与源语言默认值，造出对应提供方的只读规格；付费缺会话时拒绝'
        提供方=自身.提供方 if 自身.提供方 is not None else 配置.提供方
        源语言=自身.源语言 if 自身.源语言 is not None else 'auto'
        if 提供方=='deepseek-account' or 提供方=='deepseek-official':
            if 自身.会话标识 is None:
                raise 翻译错误('付费翻译需要一份耐久会话')
        return 翻译工具.按提供方构造规格(提供方,自身.文本,自身.目标语言,源语言,自身.会话标识)


@数据类(frozen=True)
class 谷歌翻译规格:
    '谷歌匿名端点的已解析翻译规格'
    提供方='google'
    协议名='google-form-v1'
    自有查询键=('client','sl','tl','dt','q')
    文本:str
    目标语言:str
    源语言:str
    会话标识:str|None=None

    def 改写语言标签(自身,标签:str)->str:
        '常见中文地区标签按谷歌端点改写，其余原样'
        小写=标签.lower()
        if 小写 in ('zh','zh-cn','zh-sg','zh-hans'):
            return 'zh-CN'
        if 小写 in ('zh-tw','zh-hk','zh-mo','zh-hant'):
            return 'zh-TW'
        return 标签


@数据类(frozen=True)
class 必应翻译规格:
    '必应匿名端点的已解析翻译规格'
    提供方='bing'
    协议名='bing-edge-v1'
    自有查询键=('from','to','isEnterpriseClient')
    文本:str
    目标语言:str
    源语言:str
    会话标识:str|None=None

    def 改写语言标签(自身,标签:str)->str:
        '常见中文地区标签按必应端点改写，其余原样'
        小写=标签.lower()
        if 小写 in ('zh','zh-cn','zh-sg','zh-hans'):
            return 'zh-Hans'
        if 小写 in ('zh-tw','zh-hk','zh-mo','zh-hant'):
            return 'zh-Hant'
        return 标签


@数据类(frozen=True)
class 深求账号翻译规格:
    '深求账号原生路由的已解析付费翻译规格'
    提供方='deepseek-account'
    文本:str
    目标语言:str
    源语言:str
    会话标识:str


@数据类(frozen=True)
class 深求官方翻译规格:
    '深求开放接口密钥原生路由的已解析付费翻译规格'
    提供方='deepseek-official'
    文本:str
    目标语言:str
    源语言:str
    会话标识:str


@数据类(frozen=True)
class 翻译身份:
    '提供方、原文、语言与配方合成的缓存身份'
    提供方:str
    文本:str
    源语言:str
    目标语言:str
    配方:str

    @classmethod
    def 从规格(类,规格:object,配方:str)->翻译身份:
        '由已解析规格与配方生成身份'
        return 类(规格.提供方,规格.文本,规格.源语言,规格.目标语言,配方)

    def 生成身份键(自身)->str:
        '按提供方、原文、语言和配方生成缓存键'
        return 紧凑json编码([自身.提供方,自身.文本,自身.源语言,自身.目标语言,自身.配方])

    def 成请求记录(自身,元数据:dict|None=None)->dict:
        '生成会话请求记录字典；元数据缺席时不写 metadata 键'
        记录={'provider':自身.提供方,
            'text':自身.文本,
            'sourceLanguage':自身.源语言,
            'targetLanguage':自身.目标语言,
            'recipe':自身.配方,}
        if 元数据 is not None:
            记录['metadata']=元数据
        return 记录

    @classmethod
    def 从请求记录(类,记录值:object)->翻译身份:
        '校验会话请求记录并还原身份；可选 metadata 必须是普通字典'
        if not 会话词表工具.是否普通记录(记录值):
            raise 翻译错误('已存翻译记录无效或不可用')
        for 字段名 in ('provider','text','sourceLanguage','targetLanguage','recipe'):
            if 字段名 not in 记录值 or not isinstance(记录值[字段名],str):
                raise 翻译错误('已存翻译记录无效或不可用')
        if 'metadata' in 记录值 and not 会话词表工具.是否普通记录(记录值['metadata']):
            raise 翻译错误('已存翻译记录无效或不可用')
        return 类(记录值['provider'],记录值['text'],记录值['sourceLanguage'],
            记录值['targetLanguage'],记录值['recipe'])


@解析数据类(错误=翻译错误)
class 翻译结果记录:
    '会话里的成功译文以及对应请求序号'
    请求序号:int=字段(键名='requestSeq',最小值=0)
    文本:str=字段(键名='text')


@数据类(frozen=True)
class 匿名请求报文:
    '发往谷歌或必应匿名端点的一次 HTTP POST 请求'
    地址:str
    正文:bytes
    请求头:tuple

    def 生成报文头(自身)->dict:
        '把有序请求头转成交给 HTTP 客户端的映射'
        return dict(自身.请求头)


class 翻译工具:
    '机器翻译共用的值处理工具'
    @staticmethod
    def 码元数(文本:str)->int:
        '按 UTF-16 码元计长度，一个辅助平面字符算两个'
        return len(文本.encode('utf-16-le'))//2

    @staticmethod
    def 读取易失(字段:object)->object:
        '字典、列表和字符串本身就是值；只有其余对象的 get 才是易失读取'
        if isinstance(字段,(dict,list,str,bytes,bytearray)):
            return 字段
        取值=getattr(字段,'get',None)
        if callable(取值):
            return 取值()
        return 字段

    @staticmethod
    def 按提供方构造规格(提供方:str,文本:str,目标语言:str,源语言:str,会话标识:str|None)->object:
        '把提供方线上名映射成对应只读规格；未知提供方抛错'
        if 提供方=='google':
            return 谷歌翻译规格(文本,目标语言,源语言,会话标识)
        if 提供方=='bing':
            return 必应翻译规格(文本,目标语言,源语言,会话标识)
        if 提供方=='deepseek-account':
            return 深求账号翻译规格(文本,目标语言,源语言,会话标识)
        if 提供方=='deepseek-official':
            return 深求官方翻译规格(文本,目标语言,源语言,会话标识)
        raise ValueError('机器翻译提供方不认识：'+repr(提供方))

    @staticmethod
    def 解析规格(规格值:object)->object:
        '校验服务调用方规格字典并还原成对应提供方的只读规格'
        if not isinstance(规格值,dict):
            raise ValueError('翻译规格必须是对象')
        文本=规格值['text'] if 'text' in 规格值 else None
        目标语言=规格值['targetLanguage'] if 'targetLanguage' in 规格值 else None
        源语言=规格值['sourceLanguage'] if 'sourceLanguage' in 规格值 else None
        提供方=规格值['provider'] if 'provider' in 规格值 else None
        会话标识=规格值['sessionId'] if 'sessionId' in 规格值 else None
        if (not isinstance(文本,str) or not isinstance(目标语言,str)
                or not isinstance(源语言,str) or not isinstance(提供方,str)):
            raise ValueError('翻译规格缺少必需的字符串字段')
        if 会话标识 is not None and not isinstance(会话标识,str):
            raise ValueError('翻译规格的 sessionId 必须是字符串')
        if (提供方=='deepseek-account' or 提供方=='deepseek-official') and 会话标识 is None:
            raise ValueError('付费翻译规格缺少会话标识')
        return 翻译工具.按提供方构造规格(提供方,文本,目标语言,源语言,会话标识)

    @staticmethod
    def 规格转字典(规格:object)->dict:
        '把只读规格还原成服务调用方使用的驼峰字典；缺席会话不写 sessionId'
        if not isinstance(规格,(谷歌翻译规格,必应翻译规格,深求账号翻译规格,深求官方翻译规格)):
            raise ValueError('未知翻译规格')
        结果={'text':规格.文本,'targetLanguage':规格.目标语言,'sourceLanguage':规格.源语言}
        if 规格.会话标识 is not None:
            结果['sessionId']=规格.会话标识
        结果['provider']=规格.提供方
        return 结果
