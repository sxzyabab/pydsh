'名册投影：按引用计数共享名册流和观察流，终止直接交给 jobController。不登记为 jobs，那个名字是任务注册表'
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .模型 import 客户端作业模型
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['客户端作业','已结算远程结果']

class 已结算远程结果:
    '同步远程调用已经拿到的结果。等待立刻交回，不挂起'
    def __init__(自身,结果值:dict):
        '供等待原样交回'
        自身._结果值=结果值

    def 等待(自身)->dict:
        '交回已经拿到的结果'
        return 自身._结果值

class 客户端作业:
    '同一会话的名册、同一作业的观察各共享一条流'
    def __init__(自身,上下文:上下文,模型:客户端作业模型):
        '卸下时停掉还开着的流。调用方把它挂在 jobController 上'
        自身._上下文=上下文
        自身.状态=模型#界面读的是这一份
        自身._表行项={}#会话 id → 名册流
        自身._观察项={}#作业 id → 观察流
        def 拆除效果()->可调用:
            '卸下时停掉全部流'
            def 清理():
                '每条载体都停，并等到消费线程退出。一条拆除失败不挡住其余'
                打开=list(自身._表行项.values())+list(自身._观察项.values())#先记下，清空后仍能拆
                自身._表行项.clear()
                自身._观察项.clear()
                #先标停，拆除期间消费线程不再改模型
                for 流占位 in 打开:
                    流占位['stopped']=True
                for 流占位 in 打开:
                    try:
                        流占位['dispose']()
                    except BaseException as 拆除错误:
                        '载体拆除失败没有别处接收，这一条仍然算停掉'
                    线程=流占位['线程']
                    if 线程 is not None:
                        线程.join()
            return 清理
        上下文.副作用(拆除效果,'job-controller.client.streams')#跟插件一起拆

    def 终止(自身,会话标识:object,标识:str)->已结算远程结果:
        '人类终止。名册流自己会收敛，调用方用 ok 展示失败'
        try:
            值=自身._上下文.获取服务('jobController').终止作业({'sessionId':会话标识,'jobId':标识})
            return 已结算远程结果({'ok':True,'value':值})
        except BaseException as 错误:
            if not isinstance(错误,Exception):#不是可展示的失败
                raise
            return 已结算远程结果({'ok':False,'error':错误})

    def 监视表行(自身,会话标识:object)->可调用:
        '引用计数监视一名册。最后一个离开时流和行一起走'
        def 开工()->dict:
            '没有活着的项时打开名册流'
            return 自身._开表行(会话标识)
        def 清空():
            '最后一名离开后丢掉名册'
            自身.状态.丢弃表行(会话标识)
        return 自身._获取共享项(自身._表行项,str(会话标识),开工,清空)

    def 观察(自身,会话标识:object,标识:str)->可调用:
        '引用计数观察一条作业。无主作业的会话标识是 None'
        def 开工()->dict:
            '没有活着的项时打开观察流'
            return 自身._开观察(会话标识,标识)
        def 清空():
            '最后一名离开后丢掉观察态'
            自身.状态.观察已停止(标识)
        return 自身._获取共享项(自身._观察项,str(标识),开工,清空)

    def _获取共享项(自身,占位表:dict,占位键:str,开工:可调用,清空:可调用)->可调用:
        '共享还没停的项，否则新开一项，交回只减这一项的释放函数'
        现存项=占位表.get(占位键)
        if 现存项 is not None and not 现存项['stopped']:
            现存项['refs']=现存项['refs']+1
            return 自身._绑定释放(占位表,占位键,现存项,清空)
        流占位=开工()
        占位表[占位键]=流占位
        return 自身._绑定释放(占位表,占位键,流占位,清空)

    def _绑定释放(自身,占位表:dict,占位键:str,流占位:dict,清空:可调用)->可调用:
        '释放函数绑的是铸出来的那一项。同键后来换上的新流不会被这次释放拆掉'
        已释放=False#只减一次
        def 释放():
            '减引用。到零就停掉这一项，拆完后若没有后继再清空模型'
            nonlocal 已释放
            if 已释放:
                return
            已释放=True
            流占位['refs']=流占位['refs']-1
            if 流占位['refs']>0:
                return
            if 占位表.get(占位键) is 流占位:
                del 占位表[占位键]
            流占位['stopped']=True
            def 收尾():
                '拆完并等到读循环结束，没有后继才清空模型'
                try:
                    流占位['dispose']()
                except BaseException as 拆除错误:
                    return#拆除失败就留下模型
                线程=流占位['线程']
                if 线程 is not None:
                    线程.join()
                if 占位键 in 占位表:#拆的过程里已经有后继
                    return
                清空()
            threading.Thread(target=收尾, daemon=True).start()#调用方不等待
        return 释放

    def _开表行(自身,会话标识:object)->dict:
        '打开一条名册流。直接读 jobController.列出作业'
        停止事件=threading.Event()
        def 拆除():
            '取消这一代'
            停止事件.set()
        流占位={'refs':1,'stopped':False,'dispose':拆除,'线程':None}#一名引用
        def 消费():
            '把整表帧写进模型'
            见过=False#是否有过帧
            try:
                for 帧 in 自身._上下文.获取服务('jobController').列出作业({'sessionId':会话标识},停止事件):
                    if 流占位['stopped']:
                        break
                    见过=True
                    自身.状态.替换表行(会话标识,帧['jobs'])
            except BaseException as 流出错误:#终态失败不留旧表
                if not 流占位['stopped']:#不是我们自己停的
                    自身.状态.丢弃表行(会话标识)
            else:
                if not 流占位['stopped'] and not 见过:#开口前就结束
                    自身.状态.丢弃表行(会话标识)
            finally:
                流占位['stopped']=True
                流占位['dispose']()
        流占位['线程']=threading.Thread(target=消费,daemon=True)
        流占位['线程'].start()
        return 流占位

    def _开观察(自身,会话标识:object,标识:str)->dict:
        '打开一条观察流。直接读 jobController.跟随输出'
        停止事件=threading.Event()
        def 拆除():
            '取消这一代'
            停止事件.set()
        流占位={'refs':1,'stopped':False,'dispose':拆除,'线程':None}
        def 消费():
            '按帧推进观察态。终态帧离开循环'
            见过锚=False
            try:
                请求={'jobId':标识}
                if 会话标识 is not None:#有主作业才带会话，用来围栏
                    请求['sessionId']=会话标识
                起点=自身.状态.获取游标(标识)
                if 起点 is not None:
                    请求['from']=起点#绝对偏移续读
                #锚帧安装视图，输出帧追加，其余帧当终态后离开
                for 帧 in 自身._上下文.获取服务('jobController').跟随输出(请求,停止事件):
                    if 流占位['stopped']:
                        break
                    if 帧['type']=='opened':
                        见过锚=True
                        自身.状态.观察已打开(标识,帧)
                        continue
                    if 帧['type']=='output':
                        自身.状态.观察输出(标识,帧)
                        continue
                    自身.状态.观察已结算(标识)
                    break
            except BaseException as 错误:
                if not 流占位['stopped']:#不是我们自己停的
                    自身.状态.观察失败(标识,错误)
            else:
                if not 流占位['stopped'] and not 见过锚:#锚前结束
                    自身.状态.观察失败(标识,RuntimeError(f'作业观察 {标识} 在锚点之前结束'))
            finally:
                流占位['stopped']=True
                流占位['dispose']()
        流占位['线程']=threading.Thread(target=消费,daemon=True)
        流占位['线程'].start()
        return 流占位
