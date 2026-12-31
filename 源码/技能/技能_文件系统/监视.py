'''技能根监视：已存在的根交给 watchfiles，缺失的根按固定间隔 stat。

watchfiles 的读是阻塞的，登记为 D4 租用线程；缺失根的 isdir 是微秒级，登记为 D3 定时轮。
'''
from __future__ import annotations
lazy import os,threading
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,replace as 替换字段
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from watchfiles import watch as 监视变化#只在开始监视时用
lazy from ...工具.线程调度 import 线程调度器
lazy from ..技能 import 技能文件名,系统目录名
if 仅类型检查:
    from ..技能 import 技能根

默认监视稳定阈值毫秒=200
默认监视轮询间隔毫秒=100#与上游 DEFAULT_WATCH_POLL_INTERVAL_MS 对齐
默认监视项目上限=128
轮空等待秒=0.5#没有根可盯时两条线程的空转间隔
拆除等待秒=2.0#watchfiles 响应停止信号最多一个 rust 超时，给两秒余量

事件类=threading.Event
互斥锁类=threading.Lock

__all__=[
    '默认监视稳定阈值毫秒','默认监视轮询间隔毫秒','默认监视项目上限',
    '监视配置','技能根监视',
]


@数据类(frozen=True)
class 监视配置:
    '已经校验过的监视参数。开关不在这里，由来源决定要不要调用观察根'
    用轮询:bool
    稳定毫秒:int
    轮询毫秒:int
    项目上限:int


@数据类(frozen=True)
class 根项:
    '一个被盯住的技能根，以及还在用它的所有者。None 表示共享根，不由淘汰释放'
    根:技能根
    所有者:frozenset


class 技能根监视:
    '''一台上下文下所有技能根的监视器。

    根按所有者计数：同一个根被两个项目共用时，只有最后一个所有者离开才停盯。
    项目根按上限做先进先出淘汰，淘汰后目录要作废一次。
    '''
    def __init__(自身,使失效:可调用,记警告:可调用,配置:监视配置):
        '使失效 由注册表给，用来作废已完成的目录；记警告 交到上下文日志'
        自身.使失效=使失效
        自身.记警告=记警告
        自身.配置=配置
        自身.锁=互斥锁类()
        自身.启动锁=互斥锁类()#两条线程的启动权，防止并发各起一条
        自身.根表={}#根路径 → 根项
        自身.项目表={}#项目根 → 该项目的技能根路径集；插入序即最近使用序
        自身.现存集=frozenset()#当前交给 watchfiles 的根
        自身.缺失集=frozenset()#当前还不存在的根，交给 D3 轮询
        自身.已拆除=False
        自身.停止=事件类()#进程级停止，置位后两条线程都不再干活
        自身.本轮停止=事件类()#watchfiles 这一轮的退出信号，换根集合时新建
        自身.正在等=None#D4 此刻阻塞在哪个事件上。拆除只认这一个，避免抓到被换掉的旧事件
        自身.监视项=None#D4 线程的登记项
        自身.取消轮询=None#D3 排间隔的取消器

    #============================== 对提供方 ==============================
    def 观察根(自身,根列表:list):
        '按本次发现用的根表保留监视，多余的放掉'
        if 自身.已拆除:
            return
        项目分组={}
        for 根 in 根列表:
            if 根.项目根 is None:
                自身._加所有者(根,None)
            else:
                项目分组.setdefault(根.项目根,[]).append(根)
        淘汰=False
        for 项目根,分组 in 项目分组.items():
            with 自身.锁:
                自身.项目表.pop(项目根,None)#先摘再插，字典序才表示最近使用
                自身.项目表[项目根]=frozenset(根.路径 for 根 in 分组)
            for 根 in 分组:
                自身._加所有者(根,项目根)
            while True:
                with 自身.锁:
                    if len(自身.项目表)<=自身.配置.项目上限:
                        break
                    最旧=next(iter(自身.项目表))
                    被淘汰=自身.项目表.pop(最旧)
                for 路径 in 被淘汰:
                    自身._减所有者(路径,最旧)
                淘汰=True
        if 淘汰:
            自身.使失效()
        自身._重分根组()

    def 观察宿主变更(自身,路径:str):
        '第一方写入或编辑了某条路径，可能改到技能目录时作废'
        if 自身.已拆除:
            return
        if 自身._任一路径可能改到根((路径,)):
            自身.使失效()

    def 拆除(自身):
        '''停掉监视与轮询，重复调用是空操作。

        watchfiles 的阻塞读收不到「线程被杀」这种信号，只能等它下一拍看停止位，
        所以这里 join 一个有界的时长：到点仍活着就记一笔，不当作已停止，也不 raise。
        '''
        with 自身.锁:
            if 自身.已拆除:
                return
            自身.已拆除=True
            自身.根表.clear()
            自身.项目表.clear()
            正在等=自身.正在等
            取消轮询=自身.取消轮询
            监视项=自身.监视项
            自身.取消轮询=None
        自身.停止.set()
        if 正在等 is not None:
            正在等.set()
        if 取消轮询 is not None:
            取消轮询()
        if 监视项 is not None and 监视项.线程 is not threading.current_thread():
            监视项.线程.join(拆除等待秒)
            if 监视项.线程.is_alive():
                自身.记警告('技能根监视线程在等待上限内没有退出')

    #============================== 根的所有者 ==============================
    def _加所有者(自身,根:技能根,所有者:str|None):
        '记下一个所有者。共享根的所有者恒为 None，因此重复保留是幂等的'
        with 自身.锁:
            旧=自身.根表.get(根.路径)
            if 旧 is None:
                自身.根表[根.路径]=根项(根,frozenset((所有者,)))
            elif 所有者 not in 旧.所有者:
                自身.根表[根.路径]=替换字段(旧,所有者=旧.所有者|{所有者})

    def _减所有者(自身,路径:str,所有者:str):
        '去掉一个所有者；最后一个走了就忘掉这个根。共享根不由淘汰路径释放'
        with 自身.锁:
            旧=自身.根表.get(路径)
            if 旧 is None:
                return
            剩下=旧.所有者-{所有者}
            if 剩下:
                自身.根表[路径]=替换字段(旧,所有者=剩下)
            else:
                del 自身.根表[路径]

    #============================== 分根与两条线程 ==============================
    def _重分根组(自身):
        '把根表分成已存在与缺失两组。集合变了就让正在跑的那一轮退出，下一轮按新集合重开'
        with 自身.锁:
            if 自身.已拆除:
                return
            路径表=list(自身.根表)
        现存集=set()#stat 在锁外做：isdir 是一次系统调用，不该让别的线程陪着等
        缺失集=set()
        for 路径 in 路径表:
            (现存集 if os.path.isdir(路径) else 缺失集).add(路径)
        with 自身.锁:
            if 自身.已拆除:
                return
            变了=现存集!=自身.现存集
            自身.现存集=frozenset(现存集)
            自身.缺失集=frozenset(缺失集)
            本轮=自身.本轮停止
            if 变了:
                自身.本轮停止=事件类()
        if 变了:
            本轮.set()#监视线程下一轮拿新集合
        if 缺失集:
            自身._开轮询()
        else:
            自身._停轮询()
        自身._开监视线程()

    def _开监视线程(自身):
        '确保 D4 监视线程在跑。watchfiles 是阻塞读，只能放 D4'
        with 自身.启动锁:
            if 自身.已拆除 or not 自身.现存集:
                return
            if 自身.监视项 is not None and 自身.监视项.线程.is_alive():
                return
            自身.监视项=线程调度器.启动线程('D4',自身._盯现存根,'技能根监视')

    def _开轮询(自身):
        '缺失根按固定间隔 stat。纯 stat 是微秒级，放 D3 定时轮'
        with 自身.启动锁:
            if 自身.已拆除 or 自身.取消轮询 is not None:
                return
            自身.取消轮询=线程调度器.排间隔(自身.配置.轮询毫秒,自身._查缺失根)

    def _停轮询(自身):
        '没有缺失根就不必空转，下一次有缺失时再排'
        with 自身.启动锁:
            取消=自身.取消轮询
            自身.取消轮询=None
        if 取消 is not None:
            取消()

    def _盯现存根(自身):
        '盯住当前已存在的根集合，集合变了就换一组重开'
        while not 自身.停止.is_set():
            with 自身.锁:#读这一轮的事件与登记同时做，拆除才抓得到它
                本轮=自身.本轮停止
                自身.正在等=本轮
                已拆除=自身.已拆除
            现存=sorted(自身.现存集)#排序让 watchfiles 每轮的参数顺序稳定
            if not 现存 or 已拆除:
                本轮.set()
                自身.停止.wait(轮空等待秒)
                continue
            try:
                for 变更集 in 监视变化(
                    *现存,
                    stop_event=本轮,
                    debounce=自身.配置.稳定毫秒,
                    force_polling=自身.配置.用轮询,
                    poll_delay_ms=自身.配置.轮询毫秒,
                ):
                    if 自身.停止.is_set():
                        return
                    自身._处理变更(变更集)
            except Exception as 错误:
                #根被删或权限变化时 watchfiles 会抛。记一笔并重分根，让坏根转进缺失那组
                if 自身.停止.is_set():
                    return
                自身.记警告(f'技能根监视失败：{错误}')
                自身._重分根组()
                自身.停止.wait(轮空等待秒)
            finally:
                with 自身.锁:
                    if 自身.正在等 is 本轮:
                        自身.正在等=None

    def _查缺失根(自身):
        '等缺失的根出现。出现一个就作废目录，并让监视线程接进新根'
        if 自身.已拆除:
            return
        出现了=[路径 for 路径 in 自身.缺失集 if os.path.isdir(路径)]
        if not 出现了:
            return
        自身.使失效()
        自身._重分根组()

    def _处理变更(自身,变更集:set):
        '一批变化里只要有一条可能改到技能目录，就作废一次'
        if 自身._任一路径可能改到根(路径 for _变化,路径 in 变更集):
            自身.使失效()

    def _任一路径可能改到根(自身,路径集)->bool:
        '这些路径里有没有可能改到某个被盯住的根'
        with 自身.锁:
            根列表=[项.根 for 项 in 自身.根表.values()]
        for 路径 in 路径集:
            规范化=os.path.abspath(路径)
            for 根 in 根列表:
                if 是否可能改到根(根,规范化):
                    return True
        return False


def 是否可能改到根(根:技能根,路径:str)->bool:
    '''这条路径的变化是否可能改变该根的技能目录。

    只看根下两层：包目录本身与它里面的 SKILL.md。资源文件的变化不换目录
    '''
    根路径=os.path.abspath(根.路径)
    规范化=os.path.abspath(路径)
    try:
        相对=os.path.relpath(规范化,根路径)
    except ValueError:#不同盘符
        return False
    if 相对=='..' or 相对.startswith('..'+os.sep) or os.path.isabs(相对):
        return False
    if 相对=='.':
        return True
    段列表=相对.split(os.sep)
    if 根.跳过系统 and 段列表[0]==系统目录名:
        return False
    if len(段列表)==1:
        return True#平铺 md 与包目录的增删改都可能换目录
    return len(段列表)==2 and 段列表[1]==技能文件名
