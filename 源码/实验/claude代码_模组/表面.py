'提示上方的条带：经 ui.render 绘制，按住按钮回调，状态变化或模组要求时重画'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,threading#同一棵树保持代数；刷新要能从定时器重入
lazy from .元素 import 元素工具
lazy from .值 import 值工具

__all__=['表面表']

class 会话条带:
    '一次会话的当前画面'
    def __init__(自身):
        '还没画过'
        自身.代数=0#0 表示还没画
        自身.树=None
        自身.订阅=set()#上次绘制读过的 $.state 槽
        自身.动作={}#当前代的按钮回调
        自身.观察者=set()
        自身.绘制中=False
        自身.待再画=False#绘制期间又要求了一次
        自身.已关=False#忘掉之后不再画
        自身.唤醒=set()#关掉时用来结束观看
        自身.收集=None#绘制期间记下读过的槽
        自身.锁=threading.Lock()#观察队列不用这把锁

    def 快照(自身)->dict:
        '当前代'
        return {'generation':自身.代数,'tree':自身.树}

class 表面表:
    '按会话号放条带'
    def __init__(自身,宿主:dict):
        '宿主负责列数、行数、引发 ui.render 和跑按钮'
        自身.宿主=宿主
        自身.条带表={}
        自身.已丢弃=False#丢弃后不再画
        自身.锁=threading.Lock()#合并同时来的刷新

    def 当前(自身,会话号:str)->dict:
        '最新快照。还没画过就先画一次'
        条带=自身.获取条带(会话号)
        if 条带.代数==0:
            自身.刷新(会话号)
        return 条带.快照()

    def 观看(自身,会话号:str,信号:object=None):
        '先给出当前快照，之后每次重画给一次，直到条带关闭'
        条带=自身.获取条带(会话号)
        队列=[]
        醒=threading.Event()#有新快照或该结束了
        队锁=threading.Lock()
        def 观察(快照:dict):
            '放进队列并唤醒'
            with 队锁:
                队列.append(快照)
                醒.set()
        条带.观察者.add(观察)
        条带.唤醒.add(醒.set)
        try:#离开时退订
            首=自身.当前(会话号)
            交出的代=首['generation']
            yield 首
            while not 条带.已关:
                with 队锁:
                    if len(队列)>0:
                        下一份=队列.pop(0)
                    else:
                        下一份=None
                        醒.clear()
                if 下一份 is None:
                    醒.wait(0.05)#短等，避免一直占着
                    continue
                if 下一份['generation']<=交出的代:#第一次绘制可能通知两次
                    continue
                交出的代=下一份['generation']
                yield 下一份
        finally:
            条带.观察者.discard(观察)
            条带.唤醒.discard(醒.set)

    def 刷新(自身,会话号:str):
        '重画。绘制期间再来的请求合并成绘制结束后的再一次'
        条带=自身.获取条带(会话号)
        with 自身.锁:
            if 条带.绘制中:
                条带.待再画=True
                return
            条带.绘制中=True
        while True:
            自身.画一次(会话号,条带)
            with 自身.锁:
                if not 条带.待再画:
                    条带.绘制中=False
                    return
                条带.待再画=False

    def 按下(自身,会话号:str,代数:object,动作编号:object)->dict:
        '跑按钮回调并重画。旧一代的按下忽略'
        条带=自身.获取条带(会话号)
        动作=条带.动作.get(动作编号) if 代数==条带.代数 else None#必须是当前代
        if 动作 is None:
            自身.宿主['report']('条带按键被忽略：第 '+str(代数)+' 代的 '+动作编号+' 不在当前画面（第 '+str(条带.代数)+' 代）')
            return 条带.快照()
        自身.宿主['runAction'](会话号,动作)
        自身.刷新(会话号)
        return 条带.快照()

    def 读取了状态(自身,会话号:str,槽:str):
        '绘制期间读了 $.state，就订阅这个槽'
        条带=自身.条带表.get(会话号)
        if 条带 is not None and 条带.收集 is not None:
            条带.收集.add(槽)

    def 写入了状态(自身,会话号:str,槽:str):
        '订阅过的槽被写下时重画'
        条带=自身.条带表.get(会话号)
        if 条带 is None or 槽 not in 条带.订阅:
            return
        自身.刷新(会话号)

    def 忘掉(自身,会话号:str):
        '结束观看，并且不再画'
        条带=自身.条带表.get(会话号)
        if 条带 is None:
            return
        del 自身.条带表[会话号]
        条带.已关=True
        条带.观察者.clear()
        for 唤醒 in list(条带.唤醒):
            唤醒()

    def 丢弃(自身):
        '全部忘掉'
        自身.已丢弃=True
        for 会话号 in list(自身.条带表):
            自身.忘掉(会话号)

    def 获取条带(自身,会话号:str)->会话条带:
        '没有就建一条'
        条带=自身.条带表.get(会话号)
        if 条带 is None:
            条带=会话条带()
            自身.条带表[会话号]=条带
        return 条带

    def 画一次(自身,会话号:str,条带:会话条带):
        '引发 ui.render，树变了才增加代数'
        if 自身.已丢弃 or 条带.已关:
            return
        输入={
            'component':'AbovePrompt',#提示上方
            'surface':'AbovePrompt',
            'props':{
                'bodyColumns':自身.宿主['columns'],
                'hasSurvey':False,#没有调查
                'isWorking':False,#不标正在工作
                'maxRows':自身.宿主['rows'],
            },
            'viewport':{'columns':自身.宿主['columns']},
        }
        条带.收集=set()
        try:#绘制失败就画空
            树=自身.宿主['render'](会话号,输入)
        except Exception as 错误:
            自身.宿主['report']('条带绘制失败：'+值工具.消息(错误))
            树=None
        条带.订阅.clear()
        for 槽 in 条带.收集:#只留下这次绘制读过的槽
            条带.订阅.add(槽)
        条带.收集=None
        问题=元素工具.树问题(树)
        if 问题 is not None:
            自身.宿主['report']('ui.render 钩子返回的树没通过校验：'+问题)
            树=None
        动作={}
        def 收下(回调:可调用)->str:
            '分配 a0、a1'
            编号='a'+str(len(动作))
            动作[编号]=回调#宿主留着回调
            return 编号
        序列=元素工具.序列化树(树,收下)
        下一棵=None if len(序列)==0 else 序列#空树是 null
        #和上一棵序列化结果相同则代数不动，只换回调
        if 条带.代数>0 and json.dumps(下一棵,ensure_ascii=False,separators=(',',':'))==json.dumps(条带.树,ensure_ascii=False,separators=(',',':')):#同一幅画，键顺序也要一致
            条带.动作.clear()
            条带.动作.update(动作)
            return
        条带.代数+=1
        条带.树=下一棵
        条带.动作.clear()
        条带.动作.update(动作)
        快照=条带.快照()
        for 观察 in list(条带.观察者):
            观察(快照)
