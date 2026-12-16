'提示内容与收件箱准入的内部步骤'
from ....附件.附件 import 准入编码图像批次
from ..异常 import 远程错误

__all__=[]

def _活智能体(上下文,会话标识):
    '获取在线智能体：兼容英文 get 与中文 获取'
    英文获取=getattr(上下文.agents,'get',None)
    if 英文获取 is not None:
        return 英文获取(会话标识)
    return 上下文.agents.获取(会话标识)

def _有提示内容(内容):
    '是否含非空白文本或附件块。内容为 list'
    if not isinstance(内容,list):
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

def _提供方已服务(上下文,提供方):
    '提供方是否有适配器'
    for 条目 in 上下文.llm.列出提供方():
        if 条目['id']==提供方:
            return True
    return False

def _解析提示文件回执(内容,解析暂存):
    '把 file 块上的 receiptId 换成持久文件引用。返回 content 与 receiptIds'
    回执集合=set()
    解析出的块=[]
    for 内容块 in 内容:
        if not isinstance(内容块,dict) or 内容块.get('type')!='file':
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
    return {'content':解析出的块,'receiptIds':list(回执集合)}

def _准入提示内容(附件服务,内容):
    '对齐 attachments.admitPromptContent：无图直通，有图则批次准入'
    if all((not isinstance(内容块,dict)) or 内容块.get('type')!='image' for 内容块 in 内容):
        结果=[]
        for 内容块 in 内容:
            if isinstance(内容块,dict) and 内容块.get('type')=='text':
                结果.append({'type':'text','text':内容块['text']})
            elif isinstance(内容块,dict) and 内容块.get('type')=='file':
                结果.append({'type':'file','attachment':内容块['attachment']})
            else:
                结果.append(内容块)
        return 结果
    图像列表=[内容块 for 内容块 in 内容 if isinstance(内容块,dict) and 内容块.get('type')=='image']
    引用列表=准入编码图像批次(附件服务,图像列表)
    游标=0
    结果=[]
    for 内容块 in 内容:
        if isinstance(内容块,dict) and 内容块.get('type')=='text':
            结果.append({'type':'text','text':内容块['text']})
        elif isinstance(内容块,dict) and 内容块.get('type')=='file':
            结果.append({'type':'file','attachment':内容块['attachment']})
        elif isinstance(内容块,dict) and 内容块.get('type')=='image':
            结果.append({'type':'image','attachment':引用列表[游标].组字典()})
            游标+=1
        else:
            结果.append(内容块)
    return 结果

def _有同请求提示(智能体,请求标识):
    '收件箱或日志是否已有同 rpcId 的用户消息'
    def 匹配(消息):
        '是否同请求'
        源=消息['source'] if isinstance(消息,dict) and 'source' in 消息 else None
        return isinstance(源,dict) and 源.get('kind')=='user' and 源.get('rpcId')==请求标识
    if any(匹配(消息) for 消息 in 智能体.inbox.下一轮队列):
        return True
    if any(匹配(消息) for 消息 in 智能体.inbox.下一步队列):
        return True
    for 事件 in 智能体.session.snapshotEvents():
        if 事件['type']!='user/message':
            continue
        源=事件['data']['source'] if 'data' in 事件 and isinstance(事件['data'],dict) and 'source' in 事件['data'] else None
        if isinstance(源,dict) and 源.get('kind')=='user' and 源.get('rpcId')==请求标识:
            return True
    return False

def _自有序号(会话,序号):
    '对齐 Session.isOwnSeq：落在继承切口与下一 seq 之间'
    return 序号>=getattr(会话,'inheritedEventCount',0) and 序号<会话.seq
