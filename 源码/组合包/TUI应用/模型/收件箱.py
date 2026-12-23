'''收件箱。把「在等人」的审批与提问汇成一张表，并负责阻塞与计时'''
from __future__ import annotations
import threading,time
from ....工具.值 import 解析数据类,字段,任意json
from ..异常 import TUI应用错误

__all__=['条目','收件箱','等待上限','题目选项','一题请求','一题答案','提问请求']

等待上限=300

@解析数据类(错误=TUI应用错误)
class 题目选项:
    '一道题里的一个选项'
    标签:str=字段(键名='label')
    描述:str=字段(键名='description')

@解析数据类(错误=TUI应用错误)
class 一题请求:
    '一道题的短标题、题干、多选与选项'
    标识:任意json=字段(键名='id')
    标题:str=字段(键名='header')
    题干:str=字段(键名='question')
    多选:bool=字段(键名='multiSelect')
    选项:tuple[题目选项,...]=字段(键名='options')

    @classmethod
    def 从原始(类,原始:dict)->一题请求:
        '从 userQuestions 的题目载荷取值'
        标识=原始['id']
        标题=str(原始.get('header') or '')
        题干=str(原始.get('question') or '')
        多选=原始.get('multiSelect') is True
        选项表=[]
        for 选 in 原始.get('options') or []:
            选项表.append({
                'label':str(选.get('label') or ''),
                'description':str(选.get('description') or ''),})
        return 类.解析({
            'id':标识,'header':标题,'question':题干,
            'multiSelect':多选,'options':选项表,})

@解析数据类(错误=TUI应用错误)
class 一题答案:
    '一题交回的选项，自定义文本可缺'
    题号:任意json=字段(键名='id')
    选中:tuple[str,...]=字段(键名='selected')
    自定义:str|None=字段(键名='custom',默认值=None)

    def __post_init__(自身):
        '空串自定义按未填写处理，写出时不带 custom 键'
        if 自身.自定义=='':
            object.__setattr__(自身,'自定义',None)

@解析数据类(错误=TUI应用错误)
class 提问请求:
    'userQuestions 交来的一组题；没有题时题目为空 tuple'
    题目:tuple[一题请求,...]=字段(键名='questions')

    @classmethod
    def 从原始(类,原始:dict)->提问请求:
        '从请求字典的 questions 逐题转换'
        题目表=[]
        for 题 in 原始.get('questions') or []:
            题目表.append(一题请求.从原始(题).转字典())
        return 类.解析({'questions':题目表})

    def 首问摘要(自身)->str:
        '收件箱一行用的摘要'
        if len(自身.题目)==0:
            return '（空问题）'
        return 自身.题目[0].题干

    def 折答案(自身,每题选中:list,每题自定义:list)->dict:
        '把逐题选择折成服务要的 {"answers":[...]} 形状'
        答案=[]
        for 序号,题 in enumerate(自身.题目):
            选中=每题选中[序号] if 序号<len(每题选中) else []
            自定义=每题自定义[序号] if 序号<len(每题自定义) else None
            答案.append(一题答案(题.标识,tuple(选中),自定义).转字典())
        return {'answers':答案}

class 条目:
    '收件箱里的一行。可变运行态：闸在登记方与作答方之间交接结果'
    def __init__(自身,序号:int,种类:str,会话号:object,会话标题:str,摘要:str,阻塞:bool):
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

    def 等了(自身)->float:
        '从登记或上前台起算的秒数'
        起=自身.登记时刻 if 自身.前台时刻 is None else 自身.前台时刻
        return max(0,time.monotonic()-起)

class 收件箱:
    '一张跨会话的表。阻塞行的登记方在闸上等'
    @staticmethod
    def 待决序(项:条目)->tuple:
        '阻塞项在前，再按登记序号'
        return (0 if 项.阻塞 else 1,项.序号)

    def __init__(自身):
        '建空表'
        自身.锁=threading.Lock()
        自身.表=[]
        自身.下个序号=1
        自身.已关闭=False

    def _加(自身,种类:str,会话号:object,标题:str,摘要:str,阻塞:bool,工具名:str='',参数摘要:str='',理由:object=None,请求:object=None)->条目:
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

    def 等审批(自身,会话号:object,标题:str,工具名:str,参数摘要:str,理由:object)->str:
        '登记一条审批并阻塞，交回 allowed-once 或 rejected'
        摘要=工具名 if 参数摘要=='' else 工具名+'  '+参数摘要
        if 理由:
            摘要=摘要+'  ('+理由+')'
        项=自身._加('审批',会话号,标题,摘要,True,工具名,参数摘要,理由)
        项.闸.wait()
        with 自身.锁:
            结果=项.结果
        return 'allowed-once' if 结果=='allowed-once' else 'rejected'

    def 等提问(自身,会话号:object,标题:str,请求:dict)->tuple:
        '登记一个问题并阻塞，交回 (结果,原因)'
        首问=提问请求.从原始(请求).首问摘要()
        项=自身._加('提问',会话号,标题,首问,True,请求=请求)
        项.闸.wait()
        with 自身.锁:
            结果=项.结果
        if 结果 is None:
            return None,'取消'
        return 结果,'答案'

    def 上前台(自身,序号:int)->bool:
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

    def _到点(自身,项:条目):
        '前台等太久了，按超时闭合'
        with 自身.锁:
            if 项.已解决:
                return
            项.已解决=True
            项.结果=None
        项.闸.set()

    def 作答(自身,序号:int,结果:object)->bool:
        '解决一行并放开等着的线程'
        with 自身.锁:
            for 项 in 自身.表:
                if 项.序号==序号 and not 项.已解决:
                    项.已解决=True
                    项.结果=结果
                    项.闸.set()
                    return True
        return False

    def 待决(自身)->list:
        '还没解决的行，阻塞项排前面'
        with 自身.锁:
            结果=[项 for 项 in 自身.表 if not 项.已解决]
        结果.sort(key=收件箱.待决序)
        return 结果

    def 阻塞待决(自身)->list:
        '还在等人的行'
        return [项 for 项 in 自身.待决() if 项.阻塞]

    def 计数(自身)->tuple:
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
