'提示内容与收件箱准入的内部步骤'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....附件.附件 import 准入工具
lazy from ..异常 import 远程错误
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话
    from ....附件.附件 import 附件插件

__all__=['提示准入工具']

class 提示准入工具:
    '提示内容解析、文件回执替换与收件箱准入的内部步骤'

    @staticmethod
    def 活智能体(上下文:上下文,会话标识:str)->object:
        '取会话当前在线的智能体'
        return 上下文.agents.获取(会话标识)

    @staticmethod
    def 有提示内容(内容:object)->bool:
        '是否含非空白文本或附件块'
        if not isinstance(内容,(list,tuple)):
            return False
        for 内容块 in 内容:
            if not isinstance(内容块,dict):
                continue
            种类=内容块['type'] if 'type' in 内容块 else None
            if 种类!='text':
                return True
            文本=内容块['text'] if 'text' in 内容块 else ''
            if isinstance(文本,str) and len(文本.strip())>0:
                return True
        return False

    @staticmethod
    def 提供方已服务(上下文:上下文,提供方:str)->bool:
        '提供方是否有适配器'
        for 条目 in 上下文.llm.列出提供方():
            if 条目['id']==提供方:
                return True
        return False

    @staticmethod
    def 解析提示文件回执(内容:list,解析暂存:可调用)->tuple:
        '把 file 块上的 receiptId 换成持久文件引用，交回解析后的内容与回执表'
        回执集合=set()
        解析出的块=[]
        for 内容块 in 内容:
            if not isinstance(内容块,dict) or ('type' not in 内容块 or 内容块['type']!='file'):
                解析出的块.append(内容块)
                continue
            回执=内容块['receiptId'] if 'receiptId' in 内容块 else None
            附件=解析暂存(回执)
            if 附件 is None:
                raise 远程错误(
                    'session/attachment-invalid',
                    '此会话没有上传该文件。',
                    {},
                )
            回执集合.add(回执)
            解析出的块.append({'type':'file','attachment':附件})
        return 解析出的块,list(回执集合)

    @staticmethod
    def 准入提示内容(附件服务:附件插件,内容:list)->list:
        '对齐 attachments.admitPromptContent：无图直通，有图则批次准入'
        if all((not isinstance(内容块,dict)) or ('type' not in 内容块 or 内容块['type']!='image') for 内容块 in 内容):
            结果=[]
            for 内容块 in 内容:
                if isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='text':
                    结果.append({'type':'text','text':内容块['text']})
                elif isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='file':
                    结果.append({'type':'file','attachment':内容块['attachment']})
                else:
                    结果.append(内容块)
            return 结果
        图像列表=[内容块 for 内容块 in 内容 if isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='image']
        引用列表=准入工具.准入编码图像批次(附件服务,图像列表)
        游标=0
        结果=[]
        for 内容块 in 内容:
            if isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='text':
                结果.append({'type':'text','text':内容块['text']})
            elif isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='file':
                结果.append({'type':'file','attachment':内容块['attachment']})
            elif isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='image':
                结果.append({'type':'image','attachment':引用列表[游标].转字典()})
                游标+=1
            else:
                结果.append(内容块)
        return 结果

    @staticmethod
    def 有同请求提示(智能体:object,请求标识:object)->bool:
        '收件箱或日志是否已有同 rpcId 的用户消息'
        def 匹配(消息:object)->bool:
            '是否同请求'
            源=消息['source'] if isinstance(消息,dict) and 'source' in 消息 else None
            return isinstance(源,dict) and 'kind' in 源 and 源['kind']=='user' and 'rpcId' in 源 and 源['rpcId']==请求标识
        if any(匹配(消息) for 消息 in 智能体.inbox.下一轮队列):
            return True
        if any(匹配(消息) for 消息 in 智能体.inbox.下一步队列):
            return True
        for 事件 in 智能体.session.snapshotEvents():
            if 事件.类型!='user/message':
                continue
            源=事件.数据['source'] if isinstance(事件.数据,dict) and 'source' in 事件.数据 else None
            if isinstance(源,dict) and 'kind' in 源 and 源['kind']=='user' and 'rpcId' in 源 and 源['rpcId']==请求标识:
                return True
        return False

    @staticmethod
    def 自有序号(会话:会话,序号:int)->bool:
        '对齐 Session.isOwnSeq：落在继承切口与下一 seq 之间'
        return 序号>=会话.inheritedEventCount and 序号<会话.seq
