'`credentials` 命名空间宿主拥有者'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...凭据.凭据 import 凭证工具
lazy from .远程错误与中止 import 远程错误消息工具
lazy from .异常 import 远程错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...凭据.凭据 import 凭证提供方

__all__=['凭据控制器','最大描述引用数']

最大描述引用数=64#单次 describe 批上限
引用形态=re.compile(r'^[A-Za-z_][A-Za-z0-9_]*\Z',re.ASCII)#整串按 ASCII 标识符匹配

class 凭据请求工具:
    '凭据远程请求的域约束'
    @staticmethod
    def 解析请求(方法:str,模式:str,载荷:dict)->dict:
        '比生成编解码更严的域约束。载荷是线协议 dict'
        if 模式=='describe':
            引用列表=载荷['refs']
            if not isinstance(引用列表,list) or len(引用列表)>最大描述引用数:
                raise 远程错误('gateway/bad-request','载荷非法：'+方法,{'issues':[{'message':'refs 非法'}]})
            for 引用 in 引用列表:
                if not isinstance(引用,str) or 引用形态.match(引用) is None:
                    raise 远程错误('gateway/bad-request','载荷非法：'+方法,{'issues':[{'message':'ref 语法非法'}]})
            return {'refs':引用列表}
        if 模式=='set':
            引用=载荷['ref']
            秘密=载荷['value']
            if not isinstance(引用,str) or 引用形态.match(引用) is None or not isinstance(秘密,str) or 秘密=='':
                raise 远程错误('gateway/bad-request','载荷非法：'+方法,{'issues':[{'message':'set 非法'}]})
            return {'ref':引用,'value':秘密}
        if 模式=='unset':
            引用=载荷['ref']
            if not isinstance(引用,str) or 引用形态.match(引用) is None:
                raise 远程错误('gateway/bad-request','载荷非法：'+方法,{'issues':[{'message':'unset 非法'}]})
            return {'ref':引用}
        raise 远程错误('gateway/bad-request','载荷非法：'+方法,{})

def 投影凭据信息(信息:object)->dict:
    '只复制 CredentialInfo 声明字段。信息是引用描述对象'
    视图={'configured':信息.已配置,'writable':信息.可写}
    if 信息.来源 is not None:
        视图['source']=信息.来源
    return 视图

class 凭据控制器(服务):
    '把 ctx.credentials 投影到配置页可读写的面'
    def __init__(自身,上下文:上下文):
        '登记 credentialsController 服务'
        super().__init__(上下文,'credentialsController')

    def 描述凭据(自身,引用列表:list)->dict:
        '描述多个引用'
        请求=凭据请求工具.解析请求('credentials.describe','describe',{'refs':引用列表})
        凭据=自身._获取提供方()
        条目={}
        for 引用 in 请求['refs']:
            品牌引用=凭证工具.凭证引用(引用)
            信息=凭据.描述(品牌引用)
            条目[引用]=投影凭据信息(信息)
        return 条目

    def 写入凭据(自身,引用:str,秘密值:str):
        '写入秘密值（单向）'
        请求=凭据请求工具.解析请求('credentials.set','set',{'ref':引用,'value':秘密值})
        品牌引用=凭证工具.凭证引用(请求['ref'])
        def 写入():
            '调用提供方写入'
            自身._获取提供方().设置(品牌引用,请求['value'])
        自身._写入(请求['ref'],写入)

    def 移除凭据(自身,引用:str):
        '移除引用'
        请求=凭据请求工具.解析请求('credentials.unset','unset',{'ref':引用})
        品牌引用=凭证工具.凭证引用(请求['ref'])
        def 写入():
            '调用提供方移除'
            自身._获取提供方().移除(品牌引用)
        自身._写入(请求['ref'],写入)

    def _获取提供方(自身)->凭证提供方:
        '获取凭据提供方，缺席时说明如何挂载'
        凭据=自身.ctx.获取服务('credentials')
        if 凭据 is None:
            raise 远程错误('gateway/internal','凭据服务不存在：此部署的组合里没有挂载凭据提供方（例如 @deepseek-ai/dsh-credentials-local）',{})
        return 凭据

    def _写入(自身,引用:str,写入:可调用):
        '把 seam 拒绝映射为 credential/rejected'
        #OSError、ValueError、TypeError 都收成 credential/rejected
        try:
            写入()
        except OSError as 错误:
            raise 远程错误('credential/rejected',远程错误消息工具.远程错误消息(错误),{'ref':引用},原因=错误)
        except ValueError as 错误:
            raise 远程错误('credential/rejected',远程错误消息工具.远程错误消息(错误),{'ref':引用},原因=错误)
        except TypeError as 错误:
            raise 远程错误('credential/rejected',远程错误消息工具.远程错误消息(错误),{'ref':引用},原因=错误)
