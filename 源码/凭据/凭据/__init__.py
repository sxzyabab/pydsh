'凭证引用能力缝（ctx.credentials）的服务定义'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...依赖.工具 import 获取内部数据
lazy from ...模型后端.llm import 不变量错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=[
    '引用形态','引用模式','凭证工具','是否凭证引用名','键段形态','键段模式',
    '凭证键作用域','凭证键标识',
    '记录描述','记录地址','接口密钥记录','授权记录','环境项','凭证提供方',
]

@数据类(frozen=True)
class 记录描述:
    '配置面看到的一条记录，不含值。未配置时种类是 None'
    已配置:bool
    可写:bool
    种类:object=None

@数据类(frozen=True)
class 记录地址:
    '列举时的一条地址'
    记录键:object
    种类:object

@数据类(frozen=True)
class 环境项:
    '接口密钥记录上的一条环境变量'
    名称:str
    取值:str

@数据类(frozen=True)
class 接口密钥记录:
    '本仓认识的接口密钥记录'
    种类:str
    密钥:str|None=None
    环境:tuple=()

    @classmethod
    def 从原始(类,数据:dict)->接口密钥记录:
        '从落盘字典读出接口密钥记录'
        密钥=None
        if 'key' in 数据 and 数据['key'] is not None:
            密钥=数据['key']
        环境=()
        if 'env' in 数据 and 数据['env'] is not None:
            条目=[]
            for 名称,取值 in 数据['env'].items():
                条目.append(环境项(名称,取值))
            环境=tuple(条目)
        return 类('api-key',密钥,环境)

    def 转字典(自身)->dict:
        '写成落盘字典。缺席字段省略'
        结果={'kind':'api-key'}
        if 自身.密钥 is not None:
            结果['key']=自身.密钥
        if len(自身.环境)>0:
            环境={}
            for 一项 in 自身.环境:
                环境[一项.名称]=一项.取值
            结果['env']=环境
        return 结果

@数据类(frozen=True)
class 授权记录:
    '所有者自己解释的授权载荷'
    种类:str
    载荷:object

    @classmethod
    def 从原始(类,数据:dict)->授权记录:
        '从落盘字典读出授权记录'
        return 类('grant',数据['payload'])

    def 转字典(自身)->dict:
        '写成落盘字典'
        return {'kind':'grant','payload':自身.载荷}

引用形态='^[A-Za-z_][A-Za-z0-9_]*$'#POSIX 标识符
引用模式=re.compile(引用形态)
键段形态='^[a-z][a-z0-9-]*$'#小写连字符
键段模式=re.compile(键段形态)

class 凭证工具:
    '凭证引用与凭证键的命名、拼装与解析'

    @staticmethod
    def 凭证引用(值:object)->str:
        """把原始字符串打成凭证引用。
        候选引用须为 POSIX shell 标识符，例如 DEEPSEEK_API_KEY"""
        if not isinstance(值,str) or 引用模式.fullmatch(值) is None:
            raise TypeError(f'凭证引用 "{值}" 必须是字母或下划线开头的标识符')
        return 值

    @staticmethod
    def 是否凭证键段(值:object)->bool:
        '原始字符串是否根本能作为凭证键段'
        return isinstance(值,str) and 键段模式.fullmatch(值) is not None

    @staticmethod
    def 凭证键(作用域:str,标识:str)->str:
        '把 scope 与 id 打成凭证键（`scope/id`）'
        for 段 in (作用域,标识):
            if not 凭证工具.是否凭证键段(段):
                raise TypeError(f'凭证键段 "{段}" 必须是小写字母开头，后面只含小写字母、数字或连字符')
        return 作用域+'/'+标识

    @staticmethod
    def 解析凭证键(值:str)->str:
        '把已存的 `<scope>/<id>` 字符串打成凭证键'
        段列表=值.split('/')
        if len(段列表)!=2:
            raise TypeError(f'凭证键 "{值}" 必须是「作用域/标识」两段')
        return 凭证工具.凭证键(段列表[0],段列表[1])

def 是否凭证引用名(值:object)->bool:
    '原始字符串是否根本能命名一条引用'
    return isinstance(值,str) and 引用模式.fullmatch(值) is not None

def 凭证键作用域(键:str)->str:
    '一条键所属插件的名称'
    return 键[:键.index('/')]

def 凭证键标识(键:str)->str:
    '一条键上拥有插件自己的寻址单元'
    return 键[键.index('/')+1:]

class 凭证提供方(服务):
    '抽象凭证服务。记录默认在进程内，文件后端另持久化 records 节'
    def __init__(自身,ctx:上下文):
        '把本服务登记为 credentials'
        super().__init__(ctx,'credentials')
        自身._记录表={}#非本地后端才用这张进程内表

    def 解析(自身,引用:str)->object|None:
        """把一条引用解析成当前值。
        未配置时为 None"""
        raise NotImplementedError('CredentialProvider.resolve')

    def 描述(自身,引用:str)->object:
        '为配置面描述一条引用，不暴露其值'
        raise NotImplementedError('CredentialProvider.describe')

    def 设置(自身,引用:str,存入文本:str):
        '把一个值持久写入提供方管理的可写源'
        raise NotImplementedError('CredentialProvider.set')

    def 移除(自身,引用:str):
        '从提供方管理的可写源移除一条引用'
        raise NotImplementedError('CredentialProvider.unset')

    def 读取记录(自身,凭证键:str)->接口密钥记录|授权记录|None:
        '读一条已存记录；未存时为 None'
        return 自身._记录表[凭证键] if 凭证键 in 自身._记录表 else None

    def 描述记录(自身,凭证键:str)->记录描述:
        '为配置面描述一条记录，不暴露其值'
        现存记录=自身.读取记录(凭证键)
        if 现存记录 is None:
            return 记录描述(False,True)
        return 记录描述(True,True,现存记录.种类)

    def 列举记录(自身)->list:
        '枚举每条已存记录的地址与种类'
        return [记录地址(键,记录.种类) for 键,记录 in 自身._记录表.items()]

    def 修改记录(自身,凭证键:str,变更:可调用)->接口密钥记录|授权记录|None:
        """对一条记录的读-改-写。
        变更(当前)→下一份或 None（不动）"""
        当前=自身.读取记录(凭证键)
        下一份=变更(当前)
        if 下一份 is None:
            return 当前
        自身._记录表[凭证键]=下一份
        自身.通知记录已更新(凭证键)
        return 下一份

    def 删除记录(自身,凭证键:str):
        '移除一条记录；本就不存在则为空操作'
        if 凭证键 not in 自身._记录表:
            return
        del 自身._记录表[凭证键]
        自身.通知记录已更新(凭证键)

    def 通知已更新(自身,引用:str):
        '扇出 credentials/reference-updated'
        自身._扇出('credentials/reference-updated',引用)

    def 通知记录已更新(自身,凭证键:str):
        '扇出 credentials/record-updated'
        自身._扇出('credentials/record-updated',凭证键)

    def _扇出(自身,事件名:str,主体:object):
        '两种通知共用的内含派发'
        不变量失败=None
        参数=[事件名,主体]
        事件总线=获取内部数据(自身.ctx,'属性链')['事件']
        for 监听器 in 获取内部数据(事件总线,'解析监听器')(事件总线,'emit',参数):
            try:
                监听器(主体)
            except Exception as 错误:
                if isinstance(错误,不变量错误):
                    if 不变量失败 is None:
                        不变量失败=错误
                    continue
                自身.警告监听失败(事件名,主体,错误)
        if 不变量失败 is not None:
            raise 不变量失败

    def 警告监听失败(自身,事件名:str,主体:object,错误:Exception):
        '内含监听诊断'
        自身.ctx.日志.警告('凭据：%s 的监听器失败，主体为 %s',事件名,主体)
        自身.ctx.日志.警告(错误)

default=凭证提供方
