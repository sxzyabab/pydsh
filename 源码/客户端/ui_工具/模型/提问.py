'''提问结果与提问卡的读取。

这些都是外部线协议与已记录结果的形状，所以校验集中在这里；
调用方拿到 dataclass 直接读字段。转录卡与只读面板记录是跨组件的协议载荷，保持 dict。
'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .工具块 import 工具块读取

__all__=[
    '选项','问题','答案','问答对','作答呈现','提问卡','提问解析',
]

未回答标签='未回答'
回答计数后缀=' 已回答'
答案种类='answer_to_pending_question'
未答种类='unanswered'
已答种类='answered'


@数据类(frozen=True)
class 选项:
    '一个问题的一个可选项'
    标签:str
    描述:str|None=None


@数据类(frozen=True)
class 问题:
    '一个问题与它的选项'
    编号:str
    题干:str
    标题:str|None=None
    细则:str|None=None
    选项列:tuple|None=None
    可多选:bool=False


@数据类(frozen=True)
class 答案:
    '一个问题的作答。选中项是选中的选项，自填文字是用户自己填的那句'
    编号:str
    选中项:tuple
    自填文字:str|None=None


@数据类(frozen=True)
class 问答对:
    '一个问题与它最终的答案文本列。编号只在校验完整时给出'
    问题:str
    答案列:tuple
    编号:str|None=None


@数据类(frozen=True)
class 作答呈现:
    '一次作答摊出来的三样：行摘要、转录卡与只读面板材料'
    摘要:str
    转录:dict|None
    记录:dict|None


@数据类(frozen=True)
class 提问卡:
    '一张提问记录的只读形状'
    未答:bool
    判定:str
    跳过文:str
    问答列:tuple


class 提问解析:
    '提问参数、作答结果与转录卡的读法'

    @classmethod
    def 读单答案(类,答案项:object)->答案|None:
        '一条答案：编号、选中项与可选的自由文字'
        if not 工具块读取.是记录(答案项):
            return None
        编号=答案项.get('id')
        选自=答案项.get('selected')
        if type(编号) is not str or type(选自) is not list:
            return None
        for 项 in 选自:
            if type(项) is not str:
                return None
        自定=答案项.get('custom')
        if 'custom' in 答案项 and type(自定) is not str:
            return None
        return 答案(编号=编号,选中项=tuple(选自),自填文字=自定)

    @classmethod
    def 读答案条目(类,文本:object)->tuple|None:
        '结果 JSON 里的答案。畸形则 None'
        已解析=工具块读取.解析JSON(文本)
        if not 工具块读取.是记录(已解析) or type(已解析.get('answers')) is not list:
            return None
        条目列=[]
        for 答案项 in 已解析['answers']:
            条目=类.读单答案(答案项)
            if 条目 is None:
                return None
            条目列.append(条目)
        return tuple(条目列)

    @classmethod
    def 读排队答案(类,消息:object,调用标识:object)->tuple|None:
        '还没进入步骤的插话答案'
        if (not 工具块读取.是记录(消息) or type(消息.get('content')) is not list
                or len(消息['content'])==0):
            return None
        内容=消息['content'][0]
        if (not 工具块读取.是记录(内容) or 内容.get('type')!='text'
                or type(内容.get('text')) is not str):
            return None
        已解析=工具块读取.解析JSON(内容['text'])
        if (not 工具块读取.是记录(已解析) or 已解析.get('kind')!=答案种类
                or 已解析.get('callId')!=调用标识):
            return None
        return 类.读答案条目(内容['text'])

    @staticmethod
    def 读选项条目(值:object)->tuple|None:
        '选项列表。任一条畸形则整组不要'
        if type(值) is not list:
            return None
        选项列=[]
        for 选项项 in 值:
            if not 工具块读取.是记录(选项项) or type(选项项.get('label')) is not str:
                return None
            描述=选项项.get('description')
            选项列.append(选项(
                标签=选项项['label'],
                描述=描述 if type(描述) is str else None,
            ))
        return tuple(选项列)

    @classmethod
    def 读问题条目(类,参数原文:object)->tuple|None:
        '调用 JSON 里的问题。编号重复或字段非法则 None'
        已解析=工具块读取.解析JSON(参数原文)
        if not 工具块读取.是记录(已解析) or type(已解析.get('questions')) is not list:
            return None
        if len(已解析['questions'])==0:
            return None
        问题列=[]
        编号集=set()
        for 问题项 in 已解析['questions']:
            if not 工具块读取.是记录(问题项):
                return None
            编号=问题项.get('id')
            题干=问题项.get('question')
            if type(编号) is not str or type(题干) is not str or 编号 in 编号集:
                return None
            编号集.add(编号)
            标题=问题项.get('header')
            细则=问题项.get('detail')
            问题列.append(问题(
                编号=编号,
                题干=题干,
                标题=标题 if type(标题) is str else None,
                细则=细则 if type(细则) is str else None,
                选项列=类.读选项条目(问题项.get('options')),
                可多选=问题项.get('multi_select') is True,
            ))
        return tuple(问题列)

    @staticmethod
    def 配对答案(问题表:tuple,答案表:tuple)->tuple|None:
        '按稳定编号把问题和答案配上。对不上则 None'
        if len(问题表)!=len(答案表):
            return None
        按编号={}
        for 答案项 in 答案表:
            if 答案项.编号 in 按编号:
                return None
            按编号[答案项.编号]=答案项
        配对列=[]
        for 问题项 in 问题表:
            答案项=按编号.get(问题项.编号)
            if 答案项 is None:
                return None
            答文=list(答案项.选中项)
            if 答案项.自填文字 is not None and 答案项.自填文字!='':
                答文.append(答案项.自填文字)
            配对列.append(问答对(
                问题=问题项.题干,
                答案列=tuple(答文),
                编号=问题项.编号,
            ))
        return tuple(配对列)

    @staticmethod
    def 计算已答数(答案表:tuple|list)->int:
        '选出过任何一项或填过自定文字的条数'
        已答=0
        for 答案项 in 答案表:
            if len(答案项.选中项)>0 or (答案项.自填文字 is not None and 答案项.自填文字!=''):
                已答=已答+1
        return 已答

    @staticmethod
    def 计算转录(配对列:tuple|None)->dict|None:
        '已答卡的转录材料。配不上时没有卡'
        if 配对列 is None:
            return None
        return {
            'kind':已答种类,
            'questions':[{
                'id':对.编号,
                'question':对.问题,
                'answers':list(对.答案列),
            } for 对 in 配对列],
            'skippedLabel':未回答标签,
        }

    @classmethod
    def 计算已答呈现(类,问题表:tuple|None,答案表:tuple|list)->作答呈现:
        '已答摘要、记录卡和只读面板材料'
        配对列=None if 问题表 is None else 类.配对答案(问题表,答案表)
        记录=None
        if 配对列 is not None:
            记录={'questions':问题表,'answers':答案表}
        return 作答呈现(
            摘要=str(类.计算已答数(答案表))+'/'+str(len(答案表))+回答计数后缀,
            转录=类.计算转录(配对列),
            记录=记录,
        )

    @classmethod
    def 计算已答摘要(类,文本:object)->str|None:
        '配不上整份记录时，仍尽量数已答数'
        已解析=工具块读取.解析JSON(文本)
        if not 工具块读取.是记录(已解析) or type(已解析.get('answers')) is not list:
            return None
        答案表=[]
        for 答案项 in 已解析['answers']:
            条目=类.读单答案(答案项)
            if 条目 is None:
                return None
            答案表.append(条目)
        return str(类.计算已答数(答案表))+'/'+str(len(答案表))+回答计数后缀

    @staticmethod
    def 是待答结果(文本:object)->bool:
        '成功结果仍可回答'
        已解析=工具块读取.解析JSON(文本)
        if not 工具块读取.是记录(已解析):
            return False
        return 已解析.get('pending') is True and type(已解析.get('callId')) is str

    @staticmethod
    def 是未答卡(卡:object)->bool:
        '这张提问记录是等待作答的那一种'
        return 工具块读取.是记录(卡) and 卡.get('kind')==未答种类

    @staticmethod
    def 读问答列(卡:object)->tuple:
        '''提问记录里的问题与答案。

        未答卡每项只带 question；已答卡每项带 answers。
        任一项畸形时整卡不要，返回空元组。'''
        if not 工具块读取.是记录(卡):
            return ()
        原始问答=卡.get('questions')
        if type(原始问答) not in (list,tuple):
            return ()
        问答列=[]
        for 问答 in 原始问答:
            if not 工具块读取.是记录(问答):
                return ()
            题干=问答.get('question')
            if type(题干) is not str:
                return ()
            答案列=问答.get('answers')
            if 答案列 is None:
                答案列=()
            if type(答案列) not in (list,tuple):
                return ()
            问答列.append(问答对(
                问题=题干,
                答案列=tuple(str(答案) for 答案 in 答案列),
            ))
        return tuple(问答列)

    @classmethod
    def 解析提问卡(类,卡:object)->提问卡:
        '''把外部转录卡读成只读形状。

        未答用 verdict，已答用 skippedLabel；两者缺席都为空串。'''
        未答=类.是未答卡(卡)
        判定=''
        跳过文=''
        if 工具块读取.是记录(卡):
            if type(卡.get('verdict')) is str:
                判定=卡['verdict']
            if type(卡.get('skippedLabel')) is str:
                跳过文=卡['skippedLabel']
        return 提问卡(未答=未答,判定=判定,跳过文=跳过文,问答列=类.读问答列(卡))
