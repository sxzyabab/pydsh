'每会话轮次记录器：快照、文件工具捕获、轮末差异，及释放前保留的记录'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import os,shutil,tempfile,threading
from dataclasses import dataclass
from .捕获 import 捕获文件,相同捕获
from ..比对.对比 import 对比文本
from ..比对.版本库 import (
    版本库运行器,
    团块文本,
    差异树,
    链接路径集,
    忽略路径集,
    定位版本库工作区,
    快照树,
    树团块,
    版本库工作区,
)
from ..支撑.路径 import (
    规范路径,
    展示路径自,
    持久路径自,
    是否位于内,
    是否临时路径,
    临时根列表,
    转斜杠路径,
)
from ..支撑.类型 import (
    工作区变更文件,
    工作区变更摘要,
    快照标识,
    文本差异,
    拒绝差异,
)
from ..异常 import 记录器错误
if 仅类型检查:
    from ....内核.会话 import 会话,会话事件
    from ..支撑.类型 import 工作区变更摘要,文本差异,拒绝差异
    from .捕获 import 捕获记录
__all__=['轮次记录器','记录环境']

@dataclass(frozen=True)
class 路径集:
    '一轮用来归类路径的规范目录、家目录和临时根'
    工作目录:str
    家目录:str
    临时根表:list

@dataclass(frozen=True)
class 仓库句柄:
    '已定位的 git 运行器与其工作区'
    运行器:版本库运行器
    工作区:版本库工作区

@dataclass(frozen=True)
class 基线:
    '一轮开始时的仓库与起始 tree'
    运行器:版本库运行器
    工作区:版本库工作区
    起始树:str

@dataclass(frozen=True)
class 记录环境:
    '同一插件实例下各记录器共用的限额与 git'
    运行器:object
    草稿根:str
    最大文件数:int
    最大文件字节:int
    差异超时毫秒:int
    警告:object

@dataclass(frozen=True)
class 行数计数:
    '构造变更文件用的增减行数。过大为真时不提供对比'
    增加:int
    删除:int
    二进制:bool
    过大:bool=False

@dataclass(frozen=True)
class 快照来源:
    '快照树里的一侧。种类固定为 snapshot'
    仓库:仓库句柄
    快照树:str
    路径:str
    种类:str='snapshot'

@dataclass(frozen=True)
class 拒绝来源:
    '记录时已决定不对比。拒绝为 binary 或 oversized'
    拒绝:str

@dataclass(frozen=True)
class 双侧来源:
    '待读的两侧内容'
    之前:object
    之后:object

@dataclass(frozen=True)
class 已列项:
    '一条已列入摘要的文件及其对比来源'
    文件:工作区变更文件
    来源:object

@dataclass(frozen=True)
class 已存记录:
    '已宣告摘要与按下标对齐的来源'
    摘要:工作区变更摘要
    来源表:list

超限哨兵=object()#快照侧超限标记

class 轮次状态:
    '一轮的快照、捕获与记录进度'
    def __init__(自身,轮次:int,工作目录:str):
        '打开一轮时全部进度归零。工作目录是这一轮开始时的目录'
        自身.轮次=轮次
        自身.工作目录=工作目录
        自身.路径集=None
        自身.基线=None
        自身.基线失败=False
        自身.捕获表={}
        自身.最后工具结果序号=-1
        自身.已尝试序号=-1
        自身.已记录序号=-1

def 是否二进制捕获(捕获:捕获记录)->bool:
    '捕获侧是否持有二进制内容'
    return 捕获.种类=='file' and 捕获.二进制

def 变更文件(路径集:路径集,仓库根:str,绝对路径:str,计数:行数计数)->工作区变更文件:
    '由路径集与行数构造一条工作区变更文件'
    目录=路径集.工作目录
    return 工作区变更文件(持久路径自(绝对路径,目录),
        展示路径自(绝对路径,目录,仓库根,路径集.家目录),
        计数.增加,计数.删除,计数.二进制,计数.过大)

def 展示键(列项:已列项)->str:
    '已列项按 display 排序的键'
    return 列项.文件.展示

class 轮次记录器:
    '串行化一轮的快照、捕获、记录与按需对比；临时目录随释放删除'
    def __init__(自身,会话:会话,工作目录:str,环境:记录环境):
        自身.会话=会话
        自身.工作目录=工作目录
        自身.环境=环境
        自身.链锁=threading.Lock()
        自身.状态=轮次状态(0,'')
        自身.宿主路径=None
        自身.仓库表={}
        自身.草稿=None
        自身.记录表={}

    def 移到(自身,工作目录:str):
        '记下会话此后使用的目录。已打开的一轮仍用它开始时的目录'
        自身.工作目录=工作目录

    def 开始(自身,轮次:int):
        '打开一轮并同步拍基线快照'
        状态=轮次状态(轮次,自身.工作目录)
        自身.状态=状态
        def 任务():
            自身.拍基线(状态)
        自身.入队(任务)

    def 拍基线(自身,状态:轮次状态):
        '解析路径、定位仓库并写起始 tree'
        try:
            if 自身.宿主路径 is None:
                自身.宿主路径=(规范路径(os.path.expanduser('~')),临时根列表())
            状态.路径集=路径集(os.path.realpath(状态.工作目录),自身.宿主路径[0],自身.宿主路径[1])
            仓库=自身.定位(状态.路径集.工作目录)
            if 仓库 is None:
                return
            树=快照树(仓库.运行器,仓库.工作区)
            状态.基线=基线(仓库.运行器,仓库.工作区,树)
        except Exception as 错误:
            状态.基线失败=True#不得当无仓库
            raise 错误

    def 捕获(自身,路径:str):
        '每轮每路径只捕第一次；路径是文件系统提供方给出的绝对进程路径'
        状态=自身.状态
        def 任务():
            路径集=状态.路径集
            if 路径集 is None:
                return
            绝对=规范路径(路径)
            if 绝对 in 状态.捕获表:
                return
            捕获=捕获文件(绝对,os.path.join(自身.草稿目录(),'captures'),自身.环境.最大文件字节)
            if 捕获 is not None:
                状态.捕获表[绝对]=捕获
        自身.入队(任务)

    def 观察(自身,事件:会话事件):
        '记住本轮 tool/result 的序号'
        状态=自身.状态
        if 事件.数据['turn']==状态.轮次:
            状态.最后工具结果序号=事件.序号

    def 停止中(自身,轮次:int):
        '在 turn 结束前提交记录'
        状态=自身.状态
        if 轮次!=状态.轮次:
            return
        def 任务():
            自身.记录(状态)
        自身.入队(任务)

    def 结束(自身,轮次:int):
        '若最后工具结果之后尚未尝试过记录，则再记一次'
        状态=自身.状态
        if 轮次!=状态.轮次 or 状态.已尝试序号>=状态.最后工具结果序号:
            return
        def 任务():
            自身.记录(状态)
        自身.入队(任务)

    def 已结算(自身):
        '同步入队下空操作即表示此前工作已完成'
        def 空任务():
            return None
        自身.入队(空任务)

    def 摘要(自身,序号:int)->工作区变更摘要|None:
        '返回该 workspace/changes 序号宣告的摘要，未知则 None'
        记录=自身.记录表[序号] if 序号 in 自身.记录表 else None
        return None if 记录 is None else 记录.摘要

    def 差异(自身,序号:int,下标:int)->文本差异|拒绝差异|None:
        '对比摘要中下标文件两侧；未知序号或下标返回 None'
        记录=自身.记录表[序号] if 序号 in 自身.记录表 else None
        if 记录 is None:
            return None
        文件表=记录.摘要.文件表
        来源表=记录.来源表
        if 下标<0 or 下标>=len(文件表) or 下标>=len(来源表):
            return None
        文件=文件表[下标]
        来源=来源表[下标]
        路径=文件.路径
        展示=文件.展示
        if type(来源) is 拒绝来源:
            return 拒绝差异(来源.拒绝,路径,展示)
        之前=自身.读侧(来源.之前)
        之后=自身.读侧(来源.之后)
        if 之前 is 超限哨兵 or 之后 is 超限哨兵:
            return 拒绝差异('oversized',路径,展示)
        对比=对比文本(之前,之后,自身.环境.差异超时毫秒)
        return 文本差异(路径,展示,之前 is not None,之后 is not None,对比.块表,对比.粗糙)

    def 释放(自身):
        '等当前记录做完，清空记录并删除临时目录'
        自身.记录表.clear()
        with 自身.链锁:#锁空即闲
            pass
        if 自身.草稿 is not None:
            shutil.rmtree(自身.草稿,ignore_errors=True)

    def 入队(自身,任务:可调用):
        '串行跑任务；失败则警告'
        with 自身.链锁:
            try:
                任务()
            except Exception as 错误:
                自身.环境.警告('workspace-changes: '+str(错误))

    def 草稿目录(自身)->str:
        '惰性创建本会话临时目录'
        if 自身.草稿 is None:
            自身.草稿=tempfile.mkdtemp(prefix='dsh-workspace-changes-',dir=自身.环境.草稿根)
        return 自身.草稿

    def 定位(自身,工作目录:str)->仓库句柄|None:
        '定位包围工作目录的仓库；无则返回 None 并允许下轮重试'
        if 工作目录 in 自身.仓库表:
            return 自身.仓库表[工作目录]
        运行器=自身.环境.运行器#运行器或None；由插件同步解析后传入
        if 运行器 is None:
            return None
        工作区=定位版本库工作区(运行器,工作目录,自身.草稿目录)
        if 工作区 is None:
            return None
        自身.仓库表[工作目录]=仓库句柄(运行器,工作区)
        return 自身.仓库表[工作目录]

    def 读侧(自身,来源:object)->object:
        '读一侧文本；缺失为 None；快照超限为超限哨兵'
        种类=来源.种类
        if 种类=='absent':
            return None
        if 种类=='file':
            with open(来源.文件,'r',encoding='utf-8') as 读入:
                return 读入.read()
        if 种类=='snapshot':
            仓库=来源.仓库
            团块=树团块(仓库.运行器,仓库.工作区,来源.快照树,来源.路径)
            if 团块 is None:
                return None
            if 团块.大小>自身.环境.最大文件字节:
                return 超限哨兵
            return 团块文本(仓库.运行器,仓库.工作区,团块.对象号,自身.环境.最大文件字节)
        raise 记录器错误('内容来源种类不认识')

    def 记录(自身,状态:轮次状态):
        '汇总本轮变更、追加 workspace/changes 并保存记录'
        路径集=状态.路径集
        基线=状态.基线
        #没有路径、基线失败或还没有工具结果就不记
        if 路径集 is None or 状态.基线失败 is True or 状态.最后工具结果序号<0:
            return
        状态.已尝试序号=状态.最后工具结果序号
        仓库根=基线.工作区.仓库根 if 基线 is not None else 路径集.工作目录
        列出表={}
        快照=None
        #有基线时，用两棵树的差异填进列表
        if 基线 is not None:
            之后树=快照树(基线.运行器,基线.工作区)
            快照=快照标识(基线.起始树,之后树)
            仓库=仓库句柄(基线.运行器,基线.工作区)
            for 条目 in 差异树(基线.运行器,基线.工作区,基线.起始树,之后树):
                绝对=os.path.abspath(os.path.join(仓库根,条目.路径))
                if 条目.二进制:
                    来源=拒绝来源('binary')
                else:
                    旧路径=条目.路径 if 条目.旧路径 is None else 条目.旧路径
                    来源=双侧来源(快照来源(仓库,基线.起始树,旧路径),快照来源(仓库,之后树,条目.路径))
                列出表[绝对]=已列项(变更文件(路径集,仓库根,绝对,行数计数(条目.增加,条目.删除,条目.二进制)),来源)

        #快照没盖住的捕获要再滤：嵌套仓丢掉，仓内只留被忽略的，仓外丢掉临时文件
        未覆盖路径=[绝对 for 绝对 in 状态.捕获表 if 绝对 not in 列出表]
        仓内=[绝对 for 绝对 in 未覆盖路径 if 是否位于内(仓库根,绝对)]
        if 基线 is not None and len(仓内)>0:
            链接集=链接路径集(基线.运行器,基线.工作区)
            过滤后=[]
            for 绝对 in 仓内:
                落在链接=False
                for 链接 in 链接集:
                    if 是否位于内(os.path.abspath(os.path.join(仓库根,链接)),绝对):
                        落在链接=True
                        break
                if not 落在链接:
                    过滤后.append(绝对)
            仓内=过滤后
        if 基线 is None:
            未覆盖仓内=set(转斜杠路径(os.path.relpath(绝对,仓库根)) for 绝对 in 仓内)
        else:
            未覆盖仓内=忽略路径集(基线.运行器,基线.工作区,[转斜杠路径(os.path.relpath(绝对,仓库根)) for 绝对 in 仓内])
        for 绝对 in 未覆盖路径:
            if 是否位于内(仓库根,绝对):
                未覆盖=转斜杠路径(os.path.relpath(绝对,仓库根)) in 未覆盖仓内
            else:
                未覆盖=not 是否临时路径(绝对,路径集.临时根表)
            if not 未覆盖:
                continue
            之前=状态.捕获表[绝对]
            之后=捕获文件(绝对,os.path.join(自身.草稿目录(),'captures'),自身.环境.最大文件字节)
            if 之后 is None or 相同捕获(之前,之后):
                continue
            列出表[绝对]=自身.对比项(路径集,仓库根,绝对,之前,之后)

        #按展示路径排序后截断，再追加宣告
        排序表=sorted(列出表.values(),key=展示键)
        if len(排序表)==0 and 状态.已记录序号<0:
            return
        事件=自身.会话.追加('workspace/changes',{'turn':状态.轮次})
        保留=排序表[0:自身.环境.最大文件数]
        摘要=工作区变更摘要(状态.轮次,状态.工作目录,tuple(项.文件 for 项 in 保留),len(排序表),
            sum(项.文件.增加 for 项 in 排序表),sum(项.文件.删除 for 项 in 排序表),快照)
        自身.记录表[事件.序号]=已存记录(摘要,tuple(项.来源 for 项 in 保留))
        状态.已记录序号=事件.序号

    def 对比项(自身,路径集:路径集,仓库根:str,绝对路径:str,之前:捕获记录,之后:捕获记录)->已列项:
        '由捕获对生成列表项：超限/二进制拒绝对比，否则带行数'
        def 列出(计数:行数计数,来源:object)->已列项:
            '组装已列项'
            return 已列项(变更文件(路径集,仓库根,绝对路径,计数),来源)
        if 之前.种类=='oversized' or 之后.种类=='oversized':
            return 列出(行数计数(0,0,False,True),拒绝来源('oversized'))
        if 是否二进制捕获(之前) or 是否二进制捕获(之后):
            return 列出(行数计数(0,0,True),拒绝来源('binary'))
        def 侧文本(侧:捕获记录)->str|None:
            '捕获侧转文本或 None'
            if 侧.种类!='file':
                return None
            with open(侧.文件,'r',encoding='utf-8') as 读入:
                return 读入.read()
        对比=对比文本(侧文本(之前),侧文本(之后),自身.环境.差异超时毫秒)
        return 列出(行数计数(对比.增加,对比.删除,False),双侧来源(之前,之后))
