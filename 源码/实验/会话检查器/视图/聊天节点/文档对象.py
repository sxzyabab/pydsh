'检查器自己的文档查找。只用已有的槽位和对话属性'
from __future__ import annotations

class 聊天文档工具:
    '检查器在主对话文档里查找节点'
    @staticmethod
    def 已显示(元素:object)->bool:
        '元素还在文档里，并且祖先没有被隐藏'
        if 元素 is None or not 元素.isConnected:
            return False
        if 元素.closest('[hidden]') is not None:
            return False
        窗口=元素.ownerDocument.defaultView#元素所属的页面，句柄自带连接
        祖先节点=元素
        while 祖先节点 is not None:
            样式=窗口.getComputedStyle(祖先节点)
            if 样式.display=='none' or 样式.visibility=='hidden':
                return False
            祖先节点=祖先节点.parentElement
        return True

    @staticmethod
    def 在聊天内(元素:object,对话列:object)->bool:
        '候选必须在这根列里，且属于同一块对话视图'
        if 元素 is None or 对话列 is None:
            return False
        if not 对话列.contains(元素):
            return False
        if 元素.closest('[data-sidebar-right-session]') is not None:
            return False
        return 元素.closest('[data-slot="conversation.view"]') is 对话列.closest('[data-slot="conversation.view"]')

    @staticmethod
    def 查找聊天目标(对话列:object,目标列表:list,锚表:object)->list:
        '按调用、节点、分组、回合收集候选，不改它们的显示状态'
        索引={
            'chatCallId':{},
            'chatNodeKey':{},
            'chatGroupKey':{},
            'chatTurn':{},
        }
        记录表={}

        #工具调用仍按页面标记找
        for 元素 in 对话列.querySelectorAll('[data-chat-call-id]'):
            if not 聊天文档工具.在聊天内(元素,对话列):
                continue
            属性值=元素.getAttribute('data-chat-call-id')
            if 属性值 is None:
                continue
            已有=索引['chatCallId'].get(属性值)
            if 已有 is None:
                索引['chatCallId'][属性值]=[元素]
            else:
                已有.append(元素)

        #节点、分组和回合从锚表收
        for 记录 in 锚表.全部():
            元素=记录.元素
            if not 聊天文档工具.在聊天内(元素,对话列):
                continue
            记录表[元素]=记录
            if 记录.键 is not None:
                已有=索引['chatNodeKey'].get(记录.键)
                if 已有 is None:
                    索引['chatNodeKey'][记录.键]=[元素]
                else:
                    已有.append(元素)
            if 记录.组键 is not None:
                已有=索引['chatGroupKey'].get(记录.组键)
                if 已有 is None:
                    索引['chatGroupKey'][记录.组键]=[元素]
                else:
                    已有.append(元素)
            if 记录.回合号 is not None:
                已有=索引['chatTurn'].get(记录.回合号)
                if 已有 is None:
                    索引['chatTurn'][记录.回合号]=[元素]
                else:
                    已有.append(元素)
        找到=[]
        见过=set()

        def 加入(身份名:str,属性值:object,部位:object=None):
            '把这种身份下、部位相符的元素加进结果'
            if 属性值 is None:
                return
            for 元素 in 索引[身份名].get(属性值) or []:
                if 部位 is not None:
                    记录=记录表.get(元素)
                    if 记录 is None or 记录.组分!=部位:
                        continue
                if 元素 in 见过:
                    continue
                见过.add(元素)
                找到.append(元素)

        #第一份带回合的目标先入列，其余身份按调用、节点、根调用、分组排
        回合=set()
        优先回合=None
        for 目标 in 目标列表:
            if 目标.get('turn') is not None:
                优先回合=目标.get('turn')
                break
        已加优先=False
        for 序号,目标 in enumerate(目标列表):
            if 序号>0 and 优先回合 is not None and 目标.get('turn')!=优先回合 and not 已加优先:
                加入('chatTurn',优先回合)
                已加优先=True
            加入('chatCallId',目标.get('callId'))
            加入('chatNodeKey',目标.get('nodeKey'),目标.get('groupPart'))
            加入('chatNodeKey',目标.get('nodeKey'))
            加入('chatCallId',目标.get('rootCallId'))
            加入('chatGroupKey',目标.get('groupKey'))
            if 目标.get('turn') is not None:
                回合.add(目标.get('turn'))
        for 回合号 in 回合:
            if not 已加优先 or 回合号!=优先回合:
                加入('chatTurn',回合号)
        return 找到

def 主聊天根(窗口:object)->object:
    '主对话的外层流列。侧栏和嵌套视图里的列不算'
    文档=窗口.document
    选择='[data-slot="main.conversation"] [data-slot="conversation.view"] [data-chat-flow]'
    for 元素 in 文档.querySelectorAll(选择):
        if 元素.closest('[data-sidebar-right-session], [data-step-process-body]') is not None:
            continue
        if 聊天文档工具.已显示(元素):
            return 元素
    return None
