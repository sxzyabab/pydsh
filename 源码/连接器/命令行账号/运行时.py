'一次只跑一个账号操作；观察方只读无凭据视图'
from __future__ import annotations
lazy import threading,uuid
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import urlparse
if 仅类型检查:
    from .执行器 import 命令执行器,命令结果

__all__=[
    '失败细节','账号运行时','命令失败','操作视图','操作结果','账号视图',
    '操作控制','运行选项','登记句柄',
    '页面操作','页面确认','页面按钮','页面注释','页面失败','展示块',
    '账号视图从边界',
]


@数据类(frozen=True)
class 命令失败:
    '失败操作留下的命令与退出码'
    命令:str
    退出码:int|None=None

    def 转字典(自身)->dict:
        '写成连接器账号边界字典'
        return {'command':自身.命令,'exitCode':自身.退出码}


@数据类(frozen=True)
class 操作视图:
    '一次进行中的账号操作'
    标识:str
    种类:str
    阶段:str
    可取消:bool
    授权网址:str|None=None

    def 转字典(自身)->dict:
        '写成连接器账号边界字典'
        结果={
            'id':自身.标识,'kind':自身.种类,'phase':自身.阶段,
            'cancellable':自身.可取消,
        }
        if 自身.授权网址 is not None:
            结果['authorizationUrl']=自身.授权网址
        return 结果


@数据类(frozen=True)
class 操作结果:
    '一次账号操作的结局'
    标识:str
    种类:str
    结局:str
    失败:命令失败|None=None

    def 转字典(自身)->dict:
        '写成连接器账号边界字典'
        结果={'id':自身.标识,'kind':自身.种类,'outcome':自身.结局}
        if 自身.失败 is not None:
            结果['failure']=自身.失败.转字典()
        return 结果


@数据类(frozen=True)
class 账号视图:
    '插件页读取的无凭据账号视图'
    账号:object
    操作:操作视图|None=None
    结果:操作结果|None=None

    def 转字典(自身)->dict:
        '写成连接器账号边界字典。账号保持插件对象，由展示函数读取'
        结果={'account':自身.账号}
        if 自身.操作 is not None:
            结果['operation']=自身.操作.转字典()
        if 自身.结果 is not None:
            结果['result']=自身.结果.转字典()
        return 结果


def 账号视图从边界(视图:dict)->账号视图:
    '把连接器账号交回的快照字典收成账号视图'
    操作=None
    if 'operation' in 视图 and 视图['operation'] is not None:
        一项=视图['operation']
        授权=一项['authorizationUrl'] if 'authorizationUrl' in 一项 else None
        操作=操作视图(一项['id'],一项['kind'],一项['phase'],一项['cancellable'],授权)
    结果=None
    if 'result' in 视图 and 视图['result'] is not None:
        一项=视图['result']
        失败=None
        if 'failure' in 一项 and 一项['failure'] is not None:
            失败=命令失败(一项['failure']['command'],一项['failure']['exitCode'] if 'exitCode' in 一项['failure'] else None)
        结果=操作结果(一项['id'],一项['kind'],一项['outcome'],失败)
    return 账号视图(视图['account'],操作,结果)


@数据类(frozen=True)
class 页面操作:
    '插件页上的一种操作'
    种类:str
    通知:str|None=None

    def 转字典(自身)->dict:
        结果={'kind':自身.种类}
        if 自身.通知 is not None:
            结果['notice']=自身.通知
        return 结果


@数据类(frozen=True)
class 页面确认:
    '按钮上的确认框'
    标题:str
    正文:str
    标签:str

    def 转字典(自身)->dict:
        return {'title':自身.标题,'body':自身.正文,'label':自身.标签}


@数据类(frozen=True)
class 页面按钮:
    '插件页上的一个按钮'
    标签:str
    命令:object
    变体:str|None=None
    确认:页面确认|None=None

    def 转字典(自身)->dict:
        结果={'label':自身.标签,'command':自身.命令}
        if 自身.变体 is not None:
            结果['variant']=自身.变体
        if 自身.确认 is not None:
            结果['confirm']=自身.确认.转字典()
        return 结果


@数据类(frozen=True)
class 页面注释:
    '插件页上的一条注释'
    文本:str
    按钮:页面按钮|None=None

    def 转字典(自身)->dict:
        结果={'text':自身.文本}
        if 自身.按钮 is not None:
            结果['button']=自身.按钮.转字典()
        return 结果


@数据类(frozen=True)
class 页面失败:
    '插件页上的失败说明'
    文本:str
    详情:tuple=()

    def 转字典(自身)->dict:
        结果={'text':自身.文本}
        if len(自身.详情)>0:
            结果['details']=list(自身.详情)
        return 结果


@数据类(frozen=True)
class 展示块:
    '插件页上的一块账号展示'
    阶段:str
    状态:str
    按钮:tuple=()
    注释:tuple=()
    徽章:str|None=None
    详情:str|None=None
    连接:object=None
    失败:页面失败|None=None

    def 带失败详情(自身,详情:object)->展示块:
        '失败块补上命令与退出码'
        if 自身.失败 is None:
            return 自身
        return 展示块(
            自身.阶段,自身.状态,自身.按钮,自身.注释,自身.徽章,自身.详情,自身.连接,
            页面失败(自身.失败.文本,tuple(详情)),
        )

    def 转字典(自身)->dict:
        '写成连接器账号边界字典'
        结果={
            'phase':自身.阶段,'status':自身.状态,
            'buttons':[一项.转字典() for 一项 in 自身.按钮],
            'notes':[一项.转字典() for 一项 in 自身.注释],
        }
        if 自身.徽章 is not None:
            结果['badge']=自身.徽章
        if 自身.详情 is not None:
            结果['detail']=自身.详情
        if 自身.连接 is not None:
            结果['connect']=自身.连接
        if 自身.失败 is not None:
            结果['failure']=自身.失败.转字典()
        return 结果


@数据类(frozen=True)
class 运行选项:
    '跑一条命令时是否等人，以及按行观察输出'
    等待用户:bool=False
    行回调:object=None


@数据类(frozen=True)
class 登记句柄:
    '插件自己读、写、刷新账号的句柄'
    快照:object
    发布:object
    刷新:object
    拆除:object


class 操作控制:
    '一次账号操作里插件能做的事'
    def __init__(自身,运行时:账号运行时,操作:dict):
        自身.运行时=运行时
        自身.操作=操作

    def 阶段(自身,阶段:str):
        自身.运行时._阶段(自身.操作,阶段)

    def 提供链接(自身,网址:str)->bool:
        return 自身.运行时._提供链接(自身.操作,网址)

    def 运行(自身,命令:str,参数:list,选项:运行选项|None=None)->命令结果:
        return 自身.运行时._跑命令(自身.操作,命令,参数,选项)

    def 发布(自身,账号:object):
        自身.运行时.发布(账号)


def 失败细节(失败:命令失败)->list:
    '失败操作留下的命令与退出码'
    if 失败.退出码 is None:
        return [失败.命令]
    return [失败.命令,'exit '+str(失败.退出码)]


class 账号运行时:
    '串行执行账号操作，并作为插件页 source'
    def __init__(自身,名称:str,账号:object,检查:str,可取消:object,授权宿主:object,执行:可调用,执行器:命令执行器,日志:object):
        自身.名称=名称
        自身.账号=账号
        自身.检查=检查
        自身.可取消=set(可取消)
        自身.授权宿主=set(一项.lower() for 一项 in 授权宿主)
        自身.执行=执行
        自身.执行器=执行器
        自身.日志=日志
        自身.进行中=None
        自身.结果=None
        自身.监听表=set()
        自身.已拆=False
        自身.锁=threading.Lock()

    def 发布(自身,账号:object):
        自身.账号=账号
        自身._变了()

    def 快照(自身)->账号视图:
        操作=None
        if 自身.进行中 is not None:
            操作=自身.进行中['视图']()
        return 账号视图(自身.账号,操作,自身.结果)

    def 开始(自身,种类:str)->str:
        '没有别的操作在跑时起线程，返回这次的 id'
        if 自身.已拆:
            raise RuntimeError(f'{自身.名称}：插件已经拆除')
        if 自身.进行中 is not None:
            raise RuntimeError(f'{自身.名称}：已有账号操作在进行')
        标识=str(uuid.uuid4())
        操作={
            '标识':标识,
            '种类':种类,
            '阶段':'checking',
            '授权网址':None,
            '失败':None,
            '取消':threading.Event(),
            '完成':threading.Event(),
        }
        def 视图()->操作视图:
            return 操作视图(
                操作['标识'],操作['种类'],操作['阶段'],
                操作['阶段'] in 自身.可取消,操作['授权网址'],
            )
        操作['视图']=视图
        自身.进行中=操作
        自身.结果=None
        自身._变了()
        def 跑():
            try:
                自身._执行(操作)
            finally:
                操作['完成'].set()
        threading.Thread(target=跑,daemon=True).start()
        return 标识

    def 刷新(自身):
        if 自身.进行中 is None and not 自身.已拆:
            自身.开始(自身.检查)

    def 取消(自身,标识:str):
        操作=自身.进行中
        if 操作 is None or 操作['标识']!=标识:
            return
        if 操作['阶段'] not in 自身.可取消:
            return
        操作['阶段']='cancelling'
        操作['取消'].set()
        自身._变了()
        操作['完成'].wait()

    def 观察(自身,监听:可调用)->可调用:
        自身.监听表.add(监听)
        def 停():
            自身.监听表.discard(监听)
        return 停

    def 拆除(自身):
        自身.已拆=True
        操作=自身.进行中
        if 操作 is not None:
            操作['取消'].set()
            操作['完成'].wait()
        自身.执行器.拆除()

    def _执行(自身,操作:dict):
        '执行正常返回记成功；取消或其它失败分开收场'
        控制=操作控制(自身,操作)
        try:
            自身.执行(操作['种类'],控制)
            自身.结果=操作结果(操作['标识'],操作['种类'],'succeeded')
        except Exception as 错误:
            if 操作['取消'].is_set():
                自身.结果=操作结果(操作['标识'],操作['种类'],'cancelled')
            else:
                失败=操作['失败'] if 操作['失败'] is not None else 命令失败(操作['种类'])
                自身.结果=操作结果(操作['标识'],操作['种类'],'failed',失败)
                if 自身.日志 is not None:
                    自身.日志.警告(f'{自身.名称}：账号操作失败：{错误}')
        自身.进行中=None
        自身._变了()

    def _阶段(自身,操作:dict,阶段:str):
        if 操作['取消'].is_set():
            raise RuntimeError(f'{自身.名称}：已经取消')
        操作['阶段']=阶段
        操作['授权网址']=None
        自身._变了()

    def _提供链接(自身,操作:dict,网址:str)->bool:
        '只收下已登记宿主上、不带账号的 https 链接'
        try:
            解析=urlparse(网址)
        except ValueError:
            return False
        if 解析.scheme!='https' or 解析.username or 解析.password:
            return False
        主机=(解析.hostname or '').lower()
        if not any(主机==一项 or 主机.endswith('.'+一项) for 一项 in 自身.授权宿主):
            return False
        操作['授权网址']=网址
        自身._变了()
        return True

    def _跑命令(自身,操作:dict,命令:str,参数:list,选项:运行选项|None=None)->命令结果:
        if 操作['取消'].is_set():
            raise RuntimeError(f'{自身.名称}：已经取消')
        if 选项 is None:
            选项=运行选项()
        try:
            结果=自身.执行器.运行(命令,参数,等待用户=选项.等待用户,行回调=选项.行回调)
        except Exception:
            操作['失败']=命令失败(命令)
            raise
        操作['失败']=命令失败(命令,结果.退出码)
        if 操作['取消'].is_set():
            raise RuntimeError(f'{自身.名称}：已经取消')
        return 结果

    def _变了(自身):
        for 监听 in list(自身.监听表):
            监听()
