'提供改动摘要与对比，并打开经会话文件系统校验的已声明或已改动工作区文件'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import re
lazy import threading
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from urllib.parse import urlparse,parse_qs
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...会话检索.会话查询 import 会话不存在,会话事件不存在
lazy from .异常 import 文件产出错误
lazy from .审阅存储 import 变化事件
lazy from .已呈现 import (
    呈现打开路径,呈现宿主路径,已呈现文件网址,
    读已呈现数据,读已呈现文件,
)
lazy from .改动 import (
    已改文件网址,已改文件路径,改动对比路径,改动打开路径,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=['登记呈现打开','成功停留毫秒','成功淡出毫秒','已呈现打开控制器','文件引用引导插件']

数字形态=re.compile(r'^\d+$')

缺失码=(
    'session/not-found',
    'workspace-file/not-found',
    'workspace-file/not-regular-file',
    'ENOENT',
    'ENOTDIR',
)


def 查询(请求:dict)->可调用:
    '取查询串里的第一个值'
    网址=请求['url'] if 'url' in 请求 else ''
    解析=urlparse(网址)
    参数=parse_qs(解析.query)

    def 取(名:str)->str|None:
        '缺席为 None'
        列=参数[名] if 名 in 参数 else None
        if 列 is None or len(列)==0:
            return None
        return 列[0]

    return 取


def 文本应答(状态:int,正文:str)->dict:
    '纯文本应答，不缓存'
    return {
        'status':状态,
        'headers':{
            'content-type':'text/plain;charset=UTF-8',
            'cache-control':'no-store',
        },
        'body':正文.encode('utf-8'),
    }


def 应答json(载荷:object)->dict:
    'JSON 应答，不缓存'
    return {
        'status':200,
        'headers':{
            'content-type':'application/json; charset=utf-8',
            'cache-control':'no-store',
        },
        'body':紧凑json编码(载荷).encode('utf-8'),
    }


def 空应答(状态:int)->dict:
    '无正文'
    return {'status':状态,'headers':{'cache-control':'no-store'},'body':None}


def 坐标数(值:object)->int|None:
    '纯数字'
    if type(值) is not str or 数字形态.match(值) is None:
        return None
    return int(值)


def 失败状态(错误:object)->int:
    '''找不到是 404，其余 500。

    会话检索和文件系统按类型认。工作区文件与会话控制器仍把缺失
    收成远程错误上的码，那些包这次不拆类型'''
    if isinstance(错误,(会话不存在,会话事件不存在,FileNotFoundError,NotADirectoryError)):
        return 404
    if 'code' in 错误.__dict__ and 错误.__dict__['code'] in 缺失码:
        return 404
    return 500


def 打开已校验(上下文:上下文,请求:dict,路径:str,动作:str)->dict:
    '文件经会话文件系统往返校验。目录只做宿主映射'
    信号=请求['signal'] if 'signal' in 请求 else None
    映射=上下文.fs.宿主路径转进程路径(路径)
    解析=None
    if 映射 is not None:
        解析=上下文.fs.解析(映射)
    if 映射 is None or 上下文.fs.进程路径(解析)!=路径:
        return 文本应答(422,'路径没有经过校验的宿主路径。')
    方法=请求['method'] if 'method' in 请求 else None
    if 方法=='GET':
        应用表=上下文.sessionController.工作区路径应用(
            {'path':路径},信号)
        return 应答json(应用表)
    应用=查询(请求)('application')
    参数={'path':路径}
    if 动作=='reveal':
        参数['action']='reveal'
    elif 应用 is not None:
        参数['application']=应用
    上下文.sessionController.打开工作区路径(参数,信号)
    return 空应答(204)


def 处理呈现打开(上下文:上下文,请求:dict)->dict:
    '打开一条已声明文件，或在 GET 时返回能打开它的应用'
    取=查询(请求)
    动作=取('action')
    if 动作 is None:
        动作='open'
    if 动作!='open' and 动作!='reveal':
        return 文本应答(400,'文件动作无效。')
    标识=取('sessionId')
    序号=坐标数(取('seq'))
    下标=坐标数(取('index'))
    if not 标识 or 序号 is None or 下标 is None:
        return 文本应答(400,'已呈现文件的坐标无效。')
    信号=请求['signal'] if 'signal' in 请求 else None
    try:
        桌面=上下文.sessionController.工作区桌面()
        if 桌面['available'] is not True:
            return 文本应答(409,'宿主桌面不可用。')
        读得=上下文.sessionQuery.读取事件({
            'sessionId':标识,
            'seq':序号,
            'before':0,
            'after':0,
        },信号)
        目标=读得['target']
        会话=读得['session']
        文件=None
        if type(目标) is dict and 'type' in 目标:
            if 目标['type']=='deliverables/presented':
                数据=读已呈现数据(目标['data'] if 'data' in 目标 else None)
                if 数据 is not None and 下标<len(数据.文件表):
                    文件=读已呈现文件(数据.文件表[下标])
        if 文件 is None:
            return 文本应答(404,'这次会话的结果里找不到已呈现的文件。')
        工作目录=None
        if type(会话) is dict and 'cwd' in 会话:
            工作目录=会话['cwd']
        if 工作目录 is None:
            工作目录=上下文.sandboxPolicy.工作区根
        状态=上下文.workspaceFiles.读取状态({
            'sessionId':标识,
            'workspaceRoot':工作目录,
        },文件.路径,信号)
        return 打开已校验(上下文,请求,状态['absolutePath'],动作)
    except Exception as 错误:
        return 文本应答(失败状态(错误),'已呈现文件不可用。')


def 处理改动摘要(上下文:上下文,请求:dict)->dict:
    '一条 workspace/changes 宣告的摘要，不含工作目录'
    取=查询(请求)
    标识=取('sessionId')
    序号=坐标数(取('seq'))
    if not 标识 or 序号 is None:
        return 文本应答(400,'改动摘要的坐标无效。')
    摘要=上下文.workspaceChanges.摘要(标识,序号)
    if 摘要 is None:
        return 文本应答(404,'改动摘要不可用。')
    return 应答json({
        'turn':摘要['turn'],
        'files':摘要['files'],
        'total':摘要['total'],
        'added':摘要['added'],
        'deleted':摘要['deleted'],
    })


def 改动文件坐标(请求:dict)->dict:
    '查询里的会话、序号和下标。缺了就是 400 应答'
    取=查询(请求)
    标识=取('sessionId')
    序号=坐标数(取('seq'))
    下标=坐标数(取('index'))
    if not 标识 or 序号 is None or 下标 is None:
        return 文本应答(400,'已改文件的坐标无效。')
    return {'id':标识,'seq':序号,'index':下标}


def 处理改动对比(上下文:上下文,请求:dict)->dict:
    '所列文件的对比。宿主不再提供时 404'
    坐标=改动文件坐标(请求)
    if 'status' in 坐标:
        return 坐标
    信号=请求['signal'] if 'signal' in 请求 else None
    try:
        对比=上下文.workspaceChanges.差异(
            坐标['id'],坐标['seq'],坐标['index'],信号)
        if 对比 is None:
            return 文本应答(404,'改动对比不可用。')
        return 应答json(对比)
    except Exception as 错误:
        return 文本应答(失败状态(错误),'改动对比不可用。')


def 处理改动打开(上下文:上下文,请求:dict)->dict:
    '打开摘要里的一个已改文件'
    取=查询(请求)
    动作=取('action')
    if 动作 is None:
        动作='open'
    if 动作!='open' and 动作!='reveal':
        return 文本应答(400,'文件动作无效。')
    坐标=改动文件坐标(请求)
    if 'status' in 坐标:
        return 坐标
    信号=请求['signal'] if 'signal' in 请求 else None
    try:
        桌面=上下文.sessionController.工作区桌面()
        if 桌面['available'] is not True:
            return 文本应答(409,'宿主桌面不可用。')
        改动=上下文.workspaceChanges.摘要(坐标['id'],坐标['seq'])
        if 改动 is None:
            return 文本应答(404,'改动摘要不可用。')
        文件表=改动['files']
        if 坐标['index']>=len(文件表):
            return 文本应答(404,'这份摘要里找不到已改文件。')
        文件=文件表[坐标['index']]
        状态=上下文.workspaceFiles.读取状态({
            'sessionId':坐标['id'],
            'workspaceRoot':改动['cwd'],
        },文件['path'],信号)
        return 打开已校验(上下文,请求,状态['absolutePath'],动作)
    except Exception as 错误:
        return 文本应答(失败状态(错误),'已改文件不可用。')


def 登记呈现打开(上下文:上下文):
    '桌面元数据、改动摘要与对比、已声明与已改文件打开'

    def 宿主应答(请求:dict)->dict:
        'GET present.host'
        return 应答json(上下文.sessionController.工作区桌面())

    上下文.webServer.登记获取({
        'path':呈现宿主路径,
        'methods':['GET'],
        'requestBody':'buffered',
        'fetch':宿主应答,
    })

    def 摘要应答(请求:dict)->dict:
        'GET changes.summary'
        return 处理改动摘要(上下文,请求)

    上下文.webServer.登记获取({
        'path':已改文件路径,
        'methods':['GET'],
        'requestBody':'buffered',
        'fetch':摘要应答,
    })
    在飞=set()

    def 拆除():
        '等到未完的打开和对比不再写应答'
        for 完成 in list(在飞):
            完成.wait()

    def 登记寿命()->可调用:
        '纤程卸下时拆除'
        return 拆除

    上下文.副作用(登记寿命)

    def 包一层(处理:可调用)->可调用:
        '记下在飞，拆除时能等到'
        def 应答(请求:dict)->dict:
            '带寿命调用处理'
            完成=threading.Event()
            在飞.add(完成)
            try:
                return 处理(上下文,请求)
            finally:
                完成.set()
                在飞.discard(完成)
        return 应答

    路由=(
        (呈现打开路径,['GET','POST'],处理呈现打开),
        (改动打开路径,['GET','POST'],处理改动打开),
        (改动对比路径,['GET'],处理改动对比),
    )
    for 路径,方法,处理 in 路由:
        上下文.webServer.登记获取({
            'path':路径,
            'methods':list(方法),
            'requestBody':'buffered',
            'fetch':包一层(处理),
        })


################################ 打开状态 ################################

成功停留毫秒=5000
成功淡出毫秒=200


@数据类
class 打开状态:
    '按文件动作地址的打开阶段'
    按址:dict[str,str]=字段(default_factory=dict)


@数据类
class 宿主状态:
    '桌面元数据。缺席是 None，读不到是 error'
    桌面元数据:object=None


class 已呈现打开控制器:
    '''交付卡与改动卡共用的原生打开状态。
    这个网页引擎不再通过浏览器请求宿主，每次打开都立刻落到失败态，
    状态按文件动作地址存放，桌面元数据单独一份。'''
    def __init__(自身,上下文:上下文):
        '按地址的状态与桌面元数据各一份，变化走 context 广播'
        自身.上下文=上下文
        自身.状态=打开状态()
        自身.宿主=宿主状态()

    def 读快照(自身)->打开状态:
        '按地址的打开状态。两次变化之间是同一个对象'
        return 自身.状态

    def 读宿主快照(自身)->宿主状态:
        '桌面元数据的状态'
        return 自身.宿主

    def 接页面(自身,页面:页面|None):
        '挂载把这一页交进来，没有页面说明装配错了'
        if 页面 is None:
            raise 文件产出错误('调用方没有传入页面')

    def 打开(自身,会话标识:object,序号:object,下标:object,动作:str='open',应用:object=None)->str|None:
        '打开已声明文件。同一地址正在打开时不再发'
        网址=已呈现文件网址(会话标识,序号,下标)
        return 自身._按网址打开(网址,动作)

    def 打开改动(自身,会话标识:object,序号:object,下标:object,动作:str='open',应用:object=None)->str|None:
        '打开已记录的改动文件'
        网址=已改文件网址(会话标识,序号,下标)
        return 自身._按网址打开(网址,动作)

    def _按网址打开(自身,网址:str,动作:str)->str|None:
        '同一地址正在打开或揭示时直接返回'
        快照=自身.状态.按址
        if 网址 in 快照:
            阶段=快照[网址]
            if 阶段=='opening' or 阶段=='revealing':
                return None
        进行='opening' if 动作=='open' else 'revealing'
        自身._发布(网址,进行)
        return 自身._请求(网址,动作)

    def _请求(自身,网址:str,动作:str)->str:
        '没有宿主可取，打开与揭示都落到失败态'
        自身._发布(网址,'error' if 动作=='open' else 'revealError')
        if 动作=='reveal':
            return 'revealError'
        return 'openError'

    def _发布(自身,网址:str,阶段:str):
        '把一个地址的阶段写进快照。换一份新快照，订阅者按身份比'
        按址=dict(自身.状态.按址)
        按址[网址]=阶段
        自身.状态=打开状态(按址)
        自身.上下文.广播(变化事件)

    def 加载宿主(自身):
        '读桌面元数据。这个网页引擎拿不到宿主'
        自身.宿主=宿主状态('error')
        自身.上下文.广播(变化事件)

    def 重置宿主(自身):
        '连接换了就作废桌面元数据'
        自身.宿主=宿主状态()
        自身.上下文.广播(变化事件)


################################ 插件入口 ################################

文件引用引导=(
    '优先在最终回复里直接给出主要结果，并附简短说明。'
    +'图片用于说明或对比时，用 ![说明](<path/to/image.png>)。提及图片或罗列文件时，用 [说明](<path/to/image.png>)。Markdown 的文件目标用尖括号包起来，路径含空格时尤其要这样。'
    +'不要只为列出改过的源文件就调用 present，也不要跑命令去检查会不会出现差异视图。'
    +'当单独的文件卡片能帮用户打开完整交付物时再使用 present，包括图片、Office 文档、表格和幻灯片。每个已呈现文件都会在回复下方加一张卡片，带预览和用本机应用打开。'
    +'已经在正文里展示过的结果，除非单独卡片能多提供一种打开方式，否则不要重复。'
    +'在命令、配置表达式和代码块之外，每次提到已有文件（含重复提及和表格）都要链接到相对工作目录的完整路径或绝对路径；已知行号时在目标后追加 #L24 或 #L24-L30。'
    +'标签用文件名或清晰的别名，只在需要区分文件时补上最少的父目录；标签里不要写完整路径。默认只写文件名；需要精确位置时追加 :24 或 :24–30，行号后缀里不要写 # 或 L。'
)


class 文件引用引导插件:
    '登记 Web 文件引用引导，以及已声明文件的原生打开'
    依赖=[
        'systemPrompt','sessionQuery','sessionController','workspaceFiles',
        'fs','sandboxPolicy','workspaceChanges','webServer',
    ]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        登记呈现打开(上下文)
        上下文.systemPrompt.段落(
            'ui:deliverable-file-references',
            上下文.systemPrompt.获取段落顺序('DELIVERABLE_FILE_REFERENCES'),
            文件引用引导,
        )


default=文件引用引导插件
