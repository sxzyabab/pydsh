'''转录。把会话事件与实时流帧折成块，不碰终端'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ....工具.值 import 解析数据类,字段,任意json
from ..异常 import TUI应用错误
from .块 import 助手块,工具块,待办块,用户块,通知块,转场块,内容块工具,工具参数工具
if 仅类型检查:
    from 内核.会话 import 会话事件

__all__=['转录','用量']

事件保留上限=4000
默认回灌轮数=50

@解析数据类(错误=TUI应用错误)
class 用量:
    '一轮模型调用的令牌用量，缺席的计数保持 None'
    输入令牌:任意json|None=字段(键名='inputTokens',默认值=None)
    输出令牌:任意json|None=字段(键名='outputTokens',默认值=None)

    @classmethod
    def 从原始(类,原始:object)->用量|None:
        '从事件里的 usage 载荷取值；不是对象就交回 None'
        if not isinstance(原始,dict):
            return None
        有效={}
        for 键名 in ('inputTokens','outputTokens'):
            if 键名 in 原始:
                有效[键名]=原始[键名]
        return 类.解析(有效)

    def 文本(自身)->str:
        '脚注上的用量摘要；两项都没有就交回空串'
        if 自身.输入令牌 is None and 自身.输出令牌 is None:
            return ''
        return f'输入 {自身.输入令牌} 输出 {自身.输出令牌}'

class 转录:
    '一份会话折出来的块列表，加一个正在流的助手块'
    def __init__(自身):
        '从空转录开始'
        自身.块列表=[]
        自身.事件列表=[]
        自身.用量=None
        自身.回放中=False
        自身._助手块=None
        自身._调用表={}
        自身._组首块=None
        自身._本回合已示助手=False
        自身._序号=0

    def 清空(自身):
        '整份重置'
        自身.块列表=[]
        自身.事件列表=[]
        自身.用量=None
        自身._助手块=None
        自身._调用表={}
        自身._组首块=None
        自身._本回合已示助手=False

    def _键(自身,前缀:str)->str:
        '生成唯一块键'
        自身._序号+=1
        return f'{前缀}-{自身._序号}'

    def 加通知(自身,文本:str,级别:str='信息')->通知块:
        '追加一条系统通知'
        块=通知块(自身._键('通知'),文本,级别)
        自身.块列表.append(块)
        return 块

    def 加用户(自身,文本:str)->用户块:
        '活会话里人刚说的一句，立刻上屏'
        块=用户块(自身._键('用户'),文本)
        自身.块列表.append(块)
        自身._本回合已示助手=False
        return 块

    def _收用户(自身,数据:dict):
        '人说的话只在回灌时折；活会话的输入由撰写器自己显示'
        自身._助手块=None
        if not 自身.回放中:
            return
        来源=数据.get('source') or {}
        if 来源.get('kind')!='user':
            return
        文本=内容块工具.取文本(数据.get('content') or []).strip()
        if 文本=='':
            return
        自身._本回合已示助手=False
        自身.块列表.append(用户块(自身._键('用户'),文本))

    def _收助手(自身,数据:dict):
        '助手整条消息；流里已经打过就不重复。回灌时推理只在消息体里'
        本用量=用量.从原始(数据.get('usage'))
        if 本用量 is not None:
            自身.用量=本用量
        消息=数据.get('message') or {}
        内容=消息.get('content') or []
        文本=内容块工具.取文本(内容).strip()
        块=自身._助手块
        自身._助手块=None
        if 块 is not None:
            块.落定(文本)
            return
        推理=内容块工具.取推理(内容).strip()
        if 文本=='' and 推理=='':
            return
        新=助手块(自身._键('助手'))
        新.显示标签=not 自身._本回合已示助手
        自身._本回合已示助手=True
        新.推理=推理
        新.落定(文本)
        自身.块列表.append(新)

    def _收调用(自身,数据:dict):
        '一次工具调用。与相邻调用合成一组'
        名字=str(数据.get('name') or '')
        调用号=数据.get('callId')
        摘要=工具参数工具.摘要(名字,数据.get('arguments'))
        块=工具块(自身._键('工具'),调用号,名字,摘要,数据.get('arguments'))
        前=自身.块列表[-1] if len(自身.块列表)>0 else None
        if 前 is not None and 前.种类=='工具' and 自身._组首块 is not None:
            自身._组首块.组内数=自身._组首块.组内数+1
            自身._组首块.变()
        else:
            块.组首=True
            自身._组首块=块
        自身.块列表.append(块)
        if 调用号 is not None:
            自身._调用表[调用号]=块

    def _收结果(自身,数据:dict):
        '工具结果贴回对应的调用块。callId 在 message.source 里，也有直接放顶层的'
        消息=数据.get('message') or {}
        调用号=(消息.get('source') or {}).get('callId')
        if 调用号 is None:
            调用号=数据.get('callId')
        块=自身._调用表.get(调用号)
        文本=内容块工具.取文本(消息.get('content') or []).strip()
        失败=消息.get('isError') is True
        正文=文本 if 文本!='' else ('失败' if 失败 else '完成')
        if 块 is None:
            自身.加通知(f'收到一条找不到调用的工具结果：{调用号}','警告')
            return
        块.收结果(正文,失败)
        if 失败 and 自身._组首块 is not None:
            自身._组首块.组内失败=自身._组首块.组内失败+1
            自身._组首块.变()

    def _收结束(自身,数据:dict):
        '回合结束：每种非正常结束都留一行中文'
        原因=数据.get('reason') or {}
        种类=原因.get('kind')
        if 种类=='error':
            错误=原因.get('error') or {}
            文本=(f'回合失败 {错误.get("code") or ""} {错误.get("message") or ""}').strip()
            自身.块列表.append(转场块(自身._键('转场'),文本,'错误'))
            return
        if 种类=='interrupted':
            自身.块列表.append(转场块(自身._键('转场'),'上一次进程退出打断了这一轮','警告'))
            return
        if 种类=='max-tokens':
            自身.块列表.append(转场块(自身._键('转场'),'到达输出上限，回合停止','警告'))
            return
        if 种类=='aborted':
            内层=原因.get('reason') or {}
            文本=f'回合已中止：{内层.get("kind") or 内层.get("message") or "未知原因"}'
            自身.块列表.append(转场块(自身._键('转场'),文本,'警告'))
            return
        if 种类=='completed':
            自身.块列表.append(转场块(自身._键('转场'),'完成','成功'))

    def _收待办(自身,数据:dict):
        '最新 todo/write 整表胜出'
        项列表=数据.get('todos') or []
        for 序号,块 in enumerate(自身.块列表):
            if 块.种类=='待办':
                新=待办块(块.键,项列表)
                新.展开=块.展开
                新.修订=块.修订+1
                自身.块列表[序号]=新
                return
        自身.块列表.append(待办块(自身._键('待办'),项列表))

    def 收会话事件(自身,事件:会话事件):
        '把一条已提交事件折进转录'
        种类=事件.类型
        数据=事件.数据 or {}
        自身.事件列表.append(事件)
        if len(自身.事件列表)>事件保留上限:
            自身.事件列表=自身.事件列表[-事件保留上限:]
        if 种类=='user/message':
            自身._收用户(数据)
        elif 种类=='turn/start':
            自身._本回合已示助手=False
        elif 种类=='assistant/message':
            自身._收助手(数据)
        elif 种类=='tool/call':
            自身._收调用(数据)
        elif 种类=='tool/result':
            自身._收结果(数据)
        elif 种类=='turn/end':
            自身._收结束(数据)
        elif 种类=='todo/write':
            自身._收待办(数据)

    def 收流帧(自身,帧:dict):
        '瞬时流帧接进当前助手块'
        种类=帧.get('type')
        # 新开一轮先丢掉上一块助手
        if 种类=='start':
            自身._助手块=None
            return
        # 结束帧只把正在流关掉
        if 种类=='end':
            if 自身._助手块 is not None:
                自身._助手块.正在流=False
                自身._助手块.变()
            return
        if 种类!='chunk':
            return
        块=帧.get('chunk') or {}
        块类=块.get('type')
        # 文本和推理增量接到当前块，没有块就现造
        if 块类 in ('text-delta','reasoning-delta'):
            文本=块.get('text') or ''
            if 文本=='':
                return
            if 自身._助手块 is None:
                新=助手块(自身._键('助手'))
                新.显示标签=not 自身._本回合已示助手
                自身._本回合已示助手=True
                自身._助手块=新
                自身.块列表.append(新)
            if 块类=='text-delta':
                自身._助手块.追加(文本)
            else:
                自身._助手块.追加推理(文本)
            return
        # 用量只更新脚注
        if 块类=='usage':
            新用量=用量.从原始(块.get('usage'))
            if 新用量 is not None:
                自身.用量=新用量

    def 用量文本(自身)->str:
        '脚注上的用量摘要'
        if 自身.用量 is None:
            return ''
        return 自身.用量.文本()

    def 回灌(自身,事件列表:tuple,最多轮:int=默认回灌轮数)->int:
        '折最近若干轮，交回被省略的轮数'
        自身.清空()
        轮起点=[序号 for 序号,事件 in enumerate(事件列表) if 事件.类型=='turn/start']
        起点=0
        省略=0
        if len(轮起点)>最多轮:
            起点=轮起点[len(轮起点)-最多轮]
            省略=len(轮起点)-最多轮
        自身.回放中=True
        try:
            for 事件 in 事件列表[起点:]:
                自身.收会话事件(事件)
            if 自身._助手块 is not None:
                自身._助手块.正在流=False
                自身._助手块.变()
                自身._助手块=None
        finally:
            自身.回放中=False
        if 省略>0:
            自身.块列表.insert(0,通知块(自身._键('通知'),
                f'已省略更早的 {省略} 轮，向上滚动会继续加载','信息'))
        return 省略

    def 找工具块(自身,调用号:object)->工具块|None:
        '按调用号取工具块'
        return 自身._调用表.get(调用号)
