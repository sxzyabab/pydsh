'pi-ai 认证模型与 harness 凭证平面之间的适配器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from types import SimpleNamespace as 简名空间
lazy from ...凭据.凭据 import (
    凭证工具,凭证键标识,凭证键作用域,是否凭证引用名,
    接口密钥记录 as 凭据接口密钥记录,授权记录 as 凭据授权记录,环境项,
)
lazy from ...工具.启动环境 import 启动环境工具
lazy from ..llm import 语言模型错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...凭据.凭据 import 凭证提供方

__all__=[
    '记录作用域','认证工具','接口密钥记录','授权记录','凭证列出',
]#仅中文公开名

记录作用域='llm-pi-ai'

@数据类(frozen=True)
class 接口密钥记录:
    '要落盘的 api-key。缺席的密钥或环境不写进字典'
    密钥:object=None
    环境:object=None

@数据类(frozen=True)
class 授权记录:
    '要落盘的 grant 载荷'
    载荷:object

@数据类(frozen=True)
class 凭证列出:
    '交给派爱的一条凭证列出。组回 providerId 与 type'
    提供方标识:str
    类型:str

    def 成字典(自身)->dict:
        '派爱按 providerId 与 type 读一条列出'
        return {'providerId':自身.提供方标识,'type':自身.类型}

class 认证工具:
    '凭证记录与派爱凭证之间的双向翻译，以及盖在凭证平面上的两个属性面'
    @staticmethod
    def 记录键于(提供方标识:str)->str:
        '一个 pi-ai 提供方 id 的记录地址'
        return 凭证工具.凭证键(记录作用域,提供方标识)

    @staticmethod
    def json映像(原始值:object)->object:
        'JSON 映像：数组项原样递归；普通 dict 丢掉 None 成员'
        if isinstance(原始值,list):
            return [None if 成员项 is None else 认证工具.json映像(成员项) for 成员项 in 原始值]
        if isinstance(原始值,dict) and type(原始值) is dict:
            映像={}
            for 字段名,成员 in 原始值.items():
                if 成员 is not None:
                    映像[字段名]=认证工具.json映像(成员)
            return 映像
        return 原始值

    @classmethod
    def 转派爱凭证(类,记录:object)->object:
        '把已存记录翻译成 pi-ai 期望的凭证'
        if 记录 is None:
            return None
        if 记录.种类=='api-key':
            环境=None
            if len(记录.环境)>0:
                环境={}
                for 一项 in 记录.环境:
                    环境[一项.名称]=一项.取值
            凭证={'type':'api_key'}
            if 记录.密钥 is not None:
                凭证['key']=记录.密钥
            if 环境 is not None:
                凭证['env']=环境
            return 凭证
        return 记录.载荷

    @classmethod
    def 转记录(类,凭证:object)->object:
        '把 pi-ai 凭证翻译成要存的记录'
        if isinstance(凭证,dict) and 凭证.get('type')=='api_key':
            记下=接口密钥记录(
                凭证['key'] if 'key' in 凭证 and 凭证['key'] is not None else None,
                dict(凭证['env']) if 'env' in 凭证 and 凭证['env'] is not None else None,
            )
        elif getattr(凭证,'type',None)=='api_key':
            环境=getattr(凭证,'env',None)
            记下=接口密钥记录(
                getattr(凭证,'key',None),
                None if 环境 is None else dict(环境),
            )
        else:
            载荷=凭证 if isinstance(凭证,dict) else getattr(凭证,'__dict__',凭证)
            return 凭据授权记录('grant',类.json映像(载荷))
        环境=()
        if 记下.环境 is not None:
            条目=[]
            for 名称,取值 in 记下.环境.items():
                条目.append(环境项(名称,取值))
            环境=tuple(条目)
        return 凭据接口密钥记录('api-key',记下.密钥,环境)

    @staticmethod
    def 可写仓(上下文:上下文)->凭证提供方:
        '凭证服务，或点名缺什么的失败'
        凭证=上下文.获取服务('credentials')
        if 凭证 is None:
            raise 语言模型错误(
                'llm-pi-ai: 当前组合没有凭证服务，登录产生的凭证无处可存；请挂上本地凭证服务后再登录',
                'NO_CREDENTIAL_STORE',
            )
        return 凭证

    @classmethod
    def 从上下文建凭证仓(类,上下文:上下文)->object:
        '盖在 harness 凭证记录上的 pi-ai CredentialStore（属性面）'
        #没有凭证服务，或标识不能当键，读取就当没有记录
        def 读取凭证(提供方标识:str)->object:
            凭证=上下文.获取服务('credentials')
            if 凭证 is None:
                return None
            if not 凭证工具.是否凭证键段(提供方标识):
                return None
            return 类.转派爱凭证(凭证.读取记录(类.记录键于(提供方标识)))

        #只列出本插件作用域里的记录
        def 列举()->list:
            凭证=上下文.获取服务('credentials')
            已存=凭证.列举记录() if 凭证 is not None else []
            我的=[]
            for 条目 in 已存:
                if 凭证键作用域(条目.记录键)!=记录作用域:
                    continue
                一项=凭证列出(
                    凭证键标识(条目.记录键),
                    'api_key' if 条目.种类=='api-key' else 'oauth',
                )
                我的.append(一项.成字典())
            return 我的

        #标识不能当记录地址时拒绝写入，这条路由改走 apiKeyEnv
        def 修改(提供方标识:str,变更:可调用)->object:
            '串行读改写'
            if not 凭证工具.是否凭证键段(提供方标识):
                raise 语言模型错误(
                    f'llm-pi-ai: 提供方标识 "{提供方标识}" 不能作为凭证记录地址（记录标识是小写连字符）；这条路由请用 apiKeyEnv，不要存凭证',
                    'UNSTORABLE_PROVIDER_ID',
                )

            def 变换记录(当前:object)->object:
                '把 pi 变更接到记录'
                下一=变更(类.转派爱凭证(当前))
                return None if 下一 is None else 类.转记录(下一)
            已存=类.可写仓(上下文).修改记录(类.记录键于(提供方标识),变换记录)
            return 类.转派爱凭证(已存)

        #非法标识的删除当成没有这条记录
        def 删除(提供方标识:str):
            if not 凭证工具.是否凭证键段(提供方标识):
                return
            类.可写仓(上下文).删除记录(类.记录键于(提供方标识))
        return 简名空间(read=读取凭证,list=列举,modify=修改,delete=删除)

    @staticmethod
    def 从上下文建认证上下文(上下文:上下文)->object:
        '盖在 harness 凭证平面与宿主文件系统上的 pi-ai AuthContext'
        def 环境(变量名:str)->object:
            '先凭证引用，再启动环境'
            if 是否凭证引用名(变量名):
                凭证=上下文.获取服务('credentials')
                if 凭证 is not None:
                    命中=凭证.解析(凭证工具.凭证引用(变量名))
                    if 命中 is not None:
                        return 命中.解析值
            环境项=启动环境工具.取启动环境(上下文)[变量名]
            return 环境项['value'] if 环境项 is not None else None

        def 文件存在(路径:str)->bool:
            '宿主进程文件系统'
            #~/ 先展开成家目录。问不到文件系统就当不存在
            if 路径.startswith('~/') or 路径=='~':
                展开=os.path.join(os.path.expanduser('~'),路径[1:].lstrip('/\\'))
            else:
                展开=路径
            try:
                return os.path.exists(展开)
            except OSError:
                return False
        return 简名空间(env=环境,fileExists=文件存在)

    @classmethod
    def 建认证注入(类,上下文:上下文)->object:
        '交给 createModels 的 {credentials, authContext}'
        return 简名空间(
            credentials=类.从上下文建凭证仓(上下文),
            authContext=类.从上下文建认证上下文(上下文),
        )
