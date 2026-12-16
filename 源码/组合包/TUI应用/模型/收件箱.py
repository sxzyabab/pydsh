'''收件箱。把「在等人」的审批与提问汇成一张表，并负责阻塞与计时'''
import threading,time

__all__=['条目','收件箱','等待上限']

等待上限=300

class 条目:
    '收件箱里的一行'
    def __init__(自身,序号,种类,会话号,会话标题,摘要,阻塞):
        '记下一行的全部事实'
        自身.序号=序号
        自身.种类=种类
        自身.会话号=会话号
        自身.会话标题=会话标题
        自身.摘要=摘要
        自身.阻塞=阻塞
        自身.请求=None
        自身.工具名=''
        自身.参数=''
        自身.理由=None
        自身.登记时刻=time.monotonic()
        自身.前台时刻=None
        自身.已解决=False
        自身.结果=None
        自身.闸=threading.Event()

    def 等了(自身):
        '从登记或上前台起算的秒数'
        起=自身.登记时刻 if 自身.前台时刻 is None else 自身.前台时刻
        return max(0,time.monotonic()-起)

def _待决序(项):
    '阻塞项在前，再按登记序号'
    return (0 if 项.阻塞 else 1,项.序号)

class 收件箱:
    '一张跨会话的表。阻塞行的登记方在闸上等'
    def __init__(自身):
        '建空表'
        自身.锁=threading.Lock()
        自身.表=[]
        自身.下个序号=1
        自身.已关闭=False

    def _加(自身,种类,会话号,标题,摘要,阻塞,工具名='',参数摘要='',理由=None,请求=None):
        '加一行；附加字段在表项可见前一次填好，界面线程不会看到半成品'
        with 自身.锁:
            项=条目(自身.下个序号,种类,会话号,标题,摘要,阻塞)
            项.工具名=工具名
            项.参数=参数摘要
            项.理由=理由
            项.请求=请求
            自身.下个序号+=1
            自身.表.append(项)
            if 自身.已关闭:
                项.已解决=True
                项.闸.set()
            return 项

    def 等审批(自身,会话号,标题,工具名,参数摘要,理由):
        '登记一条审批并阻塞，交回 allowed-once 或 rejected'
        摘要=工具名 if 参数摘要=='' else 工具名+'  '+参数摘要
        if 理由:
            摘要=摘要+'  ('+理由+')'
        项=自身._加('审批',会话号,标题,摘要,True,工具名,参数摘要,理由)
        项.闸.wait()
        with 自身.锁:
            结果=项.结果
        return 'allowed-once' if 结果=='allowed-once' else 'rejected'

    def 等提问(自身,会话号,标题,请求):
        '登记一个问题并阻塞，交回 (结果,原因)'
        问题列表=请求.get('questions') or []
        首问=str(问题列表[0].get('question')) if len(问题列表)>0 else '（空问题）'
        项=自身._加('提问',会话号,标题,首问,True,请求=请求)
        项.闸.wait()
        with 自身.锁:
            结果=项.结果
        if 结果 is None:
            return None,'取消'
        return 结果,'答案'

    def 上前台(自身,序号):
        '标记前台并起超时计时'
        with 自身.锁:
            命中=None
            for 项 in 自身.表:
                if 项.序号==序号 and 项.前台时刻 is None:
                    项.前台时刻=time.monotonic()
                    命中=项
                    break
        if 命中 is not None:
            计时器=threading.Timer(等待上限,自身._到点,(命中,))
            计时器.daemon=True
            计时器.start()
        return 命中 is not None

    def _到点(自身,项):
        '前台等太久了，按超时闭合'
        with 自身.锁:
            if 项.已解决:
                return
            项.已解决=True
            项.结果=None
        项.闸.set()

    def 作答(自身,序号,结果):
        '解决一行并放开等着的线程'
        with 自身.锁:
            for 项 in 自身.表:
                if 项.序号==序号 and not 项.已解决:
                    项.已解决=True
                    项.结果=结果
                    项.闸.set()
                    return True
        return False

    def 待决(自身):
        '还没解决的行，阻塞项排前面'
        with 自身.锁:
            结果=[项 for 项 in 自身.表 if not 项.已解决]
        结果.sort(key=_待决序)
        return 结果

    def 阻塞待决(自身):
        '还在等人的行'
        return [项 for 项 in 自身.待决() if 项.阻塞]

    def 计数(自身):
        '按种类数还没解决的阻塞行'
        待批=0
        待答=0
        for 项 in 自身.阻塞待决():
            if 项.种类=='审批':
                待批+=1
            else:
                待答+=1
        return 待批,待答

    def 全部放(自身):
        '退出时放开所有等待者'
        with 自身.锁:
            自身.已关闭=True
            for 项 in 自身.表:
                if not 项.已解决:
                    项.已解决=True
                    项.结果=None
                    项.闸.set()

    def 清理(自身):
        '摘掉已解决的行，免得表越来越长'
        with 自身.锁:
            自身.表=[项 for 项 in 自身.表 if not 项.已解决]
