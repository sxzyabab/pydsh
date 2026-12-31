'''在计算机操作正在动的窗口上画边框和指针，把每一次鼠标、滚动、元素操作在发出去之前先演一遍。

画面由本包自带的原生程序（动画师）绘制，由本包从 subprocess 拉起。本仓没有原生
构建链，native/bin 下不可能出现这个可执行文件，所以本插件在当前仓库里只会走
「文件不存在就什么都不挂」那一条：计算机操作照常可用，只是没有边框和指针。
本包不提供占位构建脚本。'''
from __future__ import annotations
lazy import os,sys,threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.线程调度 import 线程调度器,线程调度错误
lazy from .动画师 import 动画师,动画师可执行路径,原生架构
lazy from .异常 import 动画错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件 as 会话事件类
__all__=['动画配置','动画插件']


class 动画配置(BaseModel):
    '动画的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    超时毫秒:int=Field(
        10000,alias='timeoutMs',ge=1,le=2**31-1,
        description='一次指针动画最久压住输入多久，也是停动画师时的宽限')

class 动画插件:
    '在原生输入发出之前，用包内自带的动画师把这次操作演一遍'
    依赖=['subprocess']
    Config=动画配置

    def __init__(自身,上下文:上下文,配置值:动画配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '可执行文件不存在就什么都不挂。这是有意的：没编译过原生件就不画'
        上下文=自身.上下文
        包根=os.path.dirname(os.path.abspath(__file__))
        机器=platform.machine().lower()
        if 机器 in ('arm64','aarch64'):
            架构='arm64'
        elif 机器 in ('x86_64','amd64','x64'):
            架构='x64'
        else:
            架构=机器
        名称='dsh-cua-animator.exe' if sys.platform=='win32' else 'dsh-cua-animator'
        路径=os.path.join(包根,'native','bin',sys.platform+'-'+架构,名称)
        可执行文件=解包目录.sub(r'\1app.asar.unpacked',路径)
        if not os.path.exists(可执行文件):
            return
        宽限毫秒=自身.配置值.超时毫秒

        def 报告(错误:object):
            '动画师的失败不打断计算机操作，只进宿主日志'
            上下文.日志.警告(错误)

        动画师实例=动画师(上下文.subprocess,可执行文件,宽限毫秒,报告)
        减速=[False]#当前是否按减少动效的静态方式演
        减速锁=threading.Lock()#偏好监听与准备事件可能在不同线程上读写它
        队列=[]#不等答复的指令排队，一条 D4 工作线程按入队顺序发
        队列锁=threading.Lock()
        工作线程在跑=[False]#只在这把队列锁里读写

        def 收结果(错误:object):
            '不等答复的指令只关心有没有失败'
            if 错误 is not None:
                报告(错误)

        def 先补配置():
            '新拉起的动画师按上游做法先收当前的减速状态，再收本条指令'
            with 减速锁:
                当前减速=减速[0]
            if 动画师实例.运行中 or not 当前减速:
                return
            try:
                动画师实例.提交({'method':'configure','reducedMotion':True},收结果)
            except 动画错误 as 错误:
                报告(错误)

        def 工作循环():
            '''按入队顺序发送，队列空了就退出，下一条再起线程。

            拉起子进程是外部进程的活，不能压在 D1 上（轮次结束与智能体拆除都在 D1），
            所以不等答复的这几条交给这里。排队保证同一批 settle 与 clear 的先后不被打乱。'''
            while True:
                with 队列锁:
                    if len(队列)==0:
                        工作线程在跑[0]=False
                        return
                    项=队列.pop(0)
                try:
                    先补配置()
                    动画师实例.提交(项,收结果)
                except 动画错误 as 错误:
                    报告(错误)#送不到只记日志，下一条指令会自己再试一次拉起

        def 入队(消息:dict):
            '排一条不等答复的指令'
            with 队列锁:
                队列.append(消息)
                已有=工作线程在跑[0]
                工作线程在跑[0]=True
            if 已有:
                return
            try:
                线程调度器.启动线程('D4',工作循环,'动画师指令')
            except 线程调度错误 as 错误:
                with 队列锁:
                    队列.clear()
                    工作线程在跑[0]=False
                报告(错误)

        def 补发配置(下一值:bool):
            '减速状态变了就同步给运行中的动画师；没在跑就留到它下次启动时补'
            with 减速锁:
                if 下一值==减速[0]:
                    return
                减速[0]=下一值
            if not 动画师实例.运行中:
                return
            入队({'method':'configure','reducedMotion':下一值})

        def 挂偏好(偏好上下文:上下文):
            'CUA 提供动效偏好时才挂本插件的开关'
            # 外部约定：cuaAnimationPreference 由 dsh-cua 按当前 profile 提供。
            # blocked 是运行中可变的布尔单元格，读当前值必须走 get；
            # register 交回的拆除器撤回「本插件在显示操作动画」这条声明；
            # onChange 交回的拆除器撤销订阅。本仓还没有这个提供方，
            # 缺了它动画照常播，只是偏好页里没有这个开关
            偏好=偏好上下文.cuaAnimationPreference

            def 跟随():
                '开关变了就同步给运行中的动画师'
                补发配置(偏好.blocked.get() is True)

            def 挂开关()->可调用:
                '声明本插件会显示操作动画'
                return 偏好.register()
            偏好上下文.副作用(挂开关,'cua-animations.preference')

            def 挂监听()->可调用:
                '偏好变化回到这里'
                return 偏好.onChange(跟随)
            偏好上下文.副作用(挂监听,'cua-animations.preferenceChange')

            def 挂收尾()->可调用:
                '偏好被撤走时恢复成播放动画'
                def 收尾():
                    补发配置(False)
                return 收尾
            偏好上下文.副作用(挂收尾,'cua-animations.preferenceTeardown')
            跟随()
        上下文.依赖启动(['cuaAnimationPreference'],挂偏好)

        def 挂拆除()->可调用:
            '插件拆除时停掉动画师并等它退出'
            def 拆除():
                '释放自己把失败记进日志，不往外抛，否则会挡住这条纤程其余清理'
                动画师实例.释放()
            return 拆除
        上下文.副作用(挂拆除,'cua-animations.animator')

        def 准备(派发对象:object,载荷:dict):
            '指针输入先演一遍再放行；按键与文本不画'
            输入=载荷.get('input')
            if 输入 is None:
                return None#没有输入，或输入缺席：都不画
            种类=输入['type']
            if 种类!='pointer':
                return None#动画师不画键盘输入
            窗口=载荷.get('windowId')
            if 窗口 is None:
                return None#指针画在窗口里，没指明窗口的指针输入无从落笔
            # cua/operation-prepare 是并行事件：原生侧等所有监听器结束后才发输入，
            # 所以这里必须等动画师的答复。它的失败只进日志，与上游一致：不挡这次操作
            先补配置()
            try:
                动画师实例.请求答复({
                    'method':'point','owner':载荷['sessionId'],'window':窗口,
                    'pointer':{'x':输入['x'],'y':输入['y'],'gesture':输入['gesture']},
                    'timeoutMs':宽限毫秒,
                },2*宽限毫秒)
            except 动画错误 as 错误:
                报告(错误)
            return None
        上下文.监听('cua/operation-prepare',准备)

        def 落定(派发对象:object,载荷:dict):
            '操作在原生侧落定后给窗口补一次收尾'
            # 外部约定：finished 与上游 Promise 同义，在这里是 concurrent.futures.Future；
            # 这次原生请求结束时一定兑现（成功、失败、取消都算），兑现值是含 windowId 的字典或 None。
            # activate 与 show 带到前台的窗口只有这时才报得出来，所以要等兑现之后再发 settle
            会话标识=载荷['sessionId']
            目标=载荷.get('target')

            def 跟进(完成凭证:object):
                '凭证兑现时才跑，取结果不再阻塞'
                结局=完成凭证.result()
                窗口=None
                if isinstance(目标,dict) and 目标.get('windowId') is not None:
                    窗口=目标['windowId']
                elif isinstance(结局,dict) and 结局.get('windowId') is not None:
                    窗口=结局['windowId']
                if 窗口 is None:
                    return#两个来源都没窗口就不发
                入队({'method':'settle','owner':会话标识,'window':窗口})
            载荷['finished'].add_done_callback(跟进)
        上下文.监听('cua/operation-submit',落定)

        def 清掉(所有者:object):
            '撤掉一个会话留在边框和指针上的时间'
            if not 动画师实例.运行中:
                return#没有进程就没有可撤的东西，也不必为它拉起一个
            入队({'method':'clear','owner':所有者})

        def 会话事件(派发对象:object,会话:会话,事件:会话事件类):
            '一轮结束时清掉这个会话的覆盖层'
            if 事件.类型=='turn/end':
                清掉(会话.id)
        上下文.监听('session/event',会话事件)

        def 智能体已拆除(派发对象:object,载荷:dict):
            '智能体离开登记表时清掉它名下的覆盖层'
            清掉(载荷['agent'].id)
        上下文.监听('agent/disposed',智能体已拆除)


default=动画插件
