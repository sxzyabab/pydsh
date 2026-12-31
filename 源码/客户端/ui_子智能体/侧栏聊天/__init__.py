from __future__ import annotations
lazy from urllib.parse import unquote as 百分解码,urlparse as 解析网址,parse_qs as 解析查询
lazy from pywebbridge.元素 import div,span
lazy from ...ui_基础界面组件 import 组件
lazy from ..名录下拉 import 会话变了,会话列表变了
lazy from . import 样式_侧栏聊天
lazy from .样式_侧栏聊天 import 样式模块,所有样式
lazy from ...ui_侧边栏_右侧 import 页签变了,快捷键变了
__all__=[
    '子智能体聊天标识',
    '子智能体聊天地址前缀',
    '侧栏聊天地址工具',
    '对话槽面板',
    '侧栏聊天标签',
    '样式_侧栏聊天',
    '样式模块',
    '所有样式',
]

#组件订阅的事实名。发布方分别是对话绑定与资源地址存储
对话变了='conversation/session-changed'#ui_对话 绑定会话.订快照
资源变了='resources/changed'#资源地址存储.事件名


子智能体聊天标识='@deepseek-ai/dsh-client-ui-subagent'
子智能体聊天地址前缀='dsh-resource://subagentchat/session/'


class 侧栏聊天地址工具:
    '侧栏聊天资源地址的解析'

    @staticmethod
    def 解析子智能体聊天地址(值:object)->dict|None:
        '解析侧栏聊天资源地址。坏地址返回 None'
        #只认 subagentchat 下的 session 段
        try:
            网址=解析网址(值)
        except ValueError:
            return None
        if 网址.scheme!='dsh-resource' or 网址.hostname is None or 网址.hostname.lower()!='subagentchat':
            return None
        段表=[路径段 for 路径段 in 网址.path.split('/') if 路径段!='']
        if len(段表)!=2 or 段表[0]!='session':
            return None
        查询=解析查询(网址.query,keep_blank_values=True)
        父表=查询['parent'] if 'parent' in 查询 else []
        模式表=查询['mode'] if 'mode' in 查询 else []
        父标识=父表[0] if len(父表)>0 else None
        模式名=模式表[0] if len(模式表)>0 else None
        if 父标识 is None or 父标识=='' or 模式名 not in ('one-shot','continuable','unknown'):
            return None

        #百分号转义必须成对，否则整段地址作废
        会话段=段表[1]
        索引=0
        长度=len(会话段)
        while 索引<长度:
            if 会话段[索引]=='%':
                if 索引+2>=长度:
                    return None
                十六=会话段[索引+1:索引+3]
                if 十六[0] not in '0123456789abcdefABCDEF' or 十六[1] not in '0123456789abcdefABCDEF':
                    return None
                索引+=3
            else:
                索引+=1
        return {
            'parentSessionId':父标识,
            'childSessionId':百分解码(会话段),
            'mode':模式名,
        }


class 对话槽面板(组件):
    '子会话 Conversation 宿主'
    __样式表__=所有样式
    必需份额=('会话','对话','会话面')
    __监听事件__=(会话变了,对话变了,会话列表变了)

    def 读阶段(自身)->str:
        '按活跃、空白和父会话是否已定，选出 settling、hero 或 active'
        #有目标、已有内容或正在跑，壳就不是空白
        属性=自身.属性
        会话=属性['会话'].读快照()
        对话=属性['对话'].读快照()
        会话标识=属性['会话标识']
        目标=对话.活动目标
        if hasattr(目标,'size'):
            有目标=目标.size>0
        else:
            有目标=len(目标)>0
        活跃=有目标 or ((not 会话.还是空白) and (not 会话.正在等第一轮)) or 会话.正在运行
        if 活跃:
            壳阶段='active'
        elif 会话.已经提交过:
            壳阶段='engaging'
        else:
            壳阶段='blank'

        #可继续且父会话还没定，或空白仍在加载，算结算中
        快照表=属性['会话面'].list.取快照()
        行=None
        if isinstance(快照表,dict):
            表=快照表.get('byId')
            if isinstance(表,dict):
                行=表.get(会话标识)
        摘要空=None
        if isinstance(行,dict) and 'blank' in 行:
            摘要空=行['blank']
        子=会话.子智能体
        if 子 is None:
            父待定=False
        else:
            父待定=子['address']['mode']=='continuable' and 子.get('parentAvailable') is None
        开态=会话.打开状态
        结算中=(壳阶段=='blank' and 开态=='loading' and 摘要空 is not True) or 父待定
        英雄=壳阶段=='blank' and (开态=='open' or 摘要空 is True)
        if 结算中:
            return 'settling'
        if 英雄:
            return 'hero'
        return 'active'

    def 渲染(自身)->object:
        '把工厂节点整批换进固定外壳。会话体自己听消息'
        属性=自身.属性
        阶段=自身.读阶段()
        def 固定聊天对话视图(属性:dict)->object:
            '嵌入会话只渲染 chat 视图'
            return 属性['renderSlot']('conversation.session',{'view':'chat'})
        结果=属性['renderFactorySlot']('conversation.content',{
            'variant':'embedded',
            'phase':阶段,
            'hero':阶段=='hero',
        },{'slots':{'views':固定聊天对话视图}})
        if 结果 is None:
            return span({'style':'display:contents'})
        return div({'style':'display:contents'},结果)


class 侧栏聊天标签(组件):
    '把聊天资源的子引用包进 Conversation 槽'
    __样式表__=所有样式
    必需份额=('页签','资源','renderSlot','SessionProvider')
    __监听事件__=(页签变了,快捷键变了,资源变了)

    def 渲染(自身)->object:
        '资源有值时把对话槽节点交给会话提供者，在子会话绑定下渲染'
        属性=自身.属性
        信息=属性['页签'].读()
        标签=信息['tab']
        资源=属性['资源'].取源(标签['contentId']).读快照()
        值=资源['value'] if isinstance(资源,dict) else None
        壳属性={'class':'root','data-dsh-css':样式模块,'data-sidebar-chat':''}
        if 值 is None:
            return div(壳属性)
        子=属性['renderSlot']('sidebar.chat.conversation',{})
        if 子 is None:
            return div(壳属性)
        return div(壳属性,属性['SessionProvider']({
            'session':值['reference'],
            'children':子,
        }))

