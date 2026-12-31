'登记 @ 文件和会话引用，以及行内文件、文件夹引用方框'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...上下文.文件引用 import 文件提及工具,文件引用候选
lazy from ...上下文.会话引用 import 格式化会话引用提及,会话引用条目
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from ..ui_基础界面组件 import 文本度量工具
lazy from .异常 import 引用错误
lazy from . import (
    文件引用,
    用户文本规则,
)
lazy from .用户文本规则 import 文件引用规则,文件夹引用规则
if 仅类型检查:
    from ...依赖.cordis import 上下文

@数据类(frozen=True)
class 会话包装:
    '候选行，以及它是不是当前会话的子项'
    子项:bool
    候选行:dict

__all__=[#同目录模块，不把类再导出一层
    '文件引用','用户文本规则',
    '引用界面插件',
]

class 引用面包屑工具:
    '目录下钻载荷与页眉面包屑'

    @staticmethod
    def 目录载荷(标签:str,提及:str)->str:
        '把一个目录目的地写成 onPick 已经认识的下钻载荷'
        值={'kind':'file','fileKind':'directory','label':标签,'mention':提及}
        return 紧凑json编码(值)

    @staticmethod
    def 面包屑(查询:str,引号路径:bool,已下钻:object)->list|None:
        '只有下钻才有页眉。某一段写不成提及，就整条都不要'
        if not 已下钻:
            return None
        斜杠=查询.rfind('/')
        if 斜杠<0:
            return None
        段列表=[段 for 段 in 查询[:斜杠].split('/') if 段!='']
        屑=[{
            'label':'工作区',
            'value':引用面包屑工具.目录载荷('工作区','@"' if 引号路径 else '@'),
        }]
        for 索引,段 in enumerate(段列表):
            路径='/'.join(段列表[:索引+1])
            提及=文件提及工具.格式化文件提及(文件引用候选(路径,'directory'),引号路径)
            if 提及 is None:
                return None
            项={'label':段,'value':引用面包屑工具.目录载荷(段,提及)}
            if 索引==len(段列表)-1:
                项['current']=True
            屑.append(项)
        return 屑

class 引用界面插件:
    '登记文件和文件夹规则，以及组合的 @ 引用源'
    依赖=[
        'inputTriggers','sessions','agents','sessionFileReferences',
        'sessionReferenceResolver','sidebarRight','slots','uiConversation','dshHomePath',
    ]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        会话面=上下文.获取服务('sessions')
        上下文.uiConversation.userText.register(文件引用规则)
        上下文.uiConversation.userText.register(文件夹引用规则)

        def 登记文本节点():
            '文件引用方框和文件夹引用方框登记到同一条用户文本节点'
            def 注入文件(会话标识:object)->dict:
                '按来源会话准备打开文件'
                def 打开文件(路径:str):
                    '用该会话的工作目录编成文件地址再打开'
                    列表=会话面.list.取快照()['byId']
                    摘要=列表[会话标识] if 会话标识 in 列表 else None
                    工作目录=None if 摘要 is None else 摘要.get('cwd')
                    上下文.sidebarRight.打开资源(工作区路径工具.文件地址为(会话标识,工作目录,路径))

                return {'openFile':打开文件}

            yield 上下文.slots.register({
                'name':'conversation.user.text.node',
                'key':'file',
                'priority':100,
                'inject':注入文件,
            },文件引用.文件引用)
            yield 上下文.slots.register({
                'name':'conversation.user.text.node',
                'key':'folder',
                'priority':100,
            },文件引用.文件夹引用)

        上下文.slots.inject('conversation.user.text.node',登记文本节点)#等槽位声明后再登记

        #历史打开之后才发现候选；文件在前，子智能体其次
        def 列出候选(会话:object,请求:dict)->list:
            '持留到历史打开后发现文件和会话。文件在前，子智能体其次，其余会话在后'
            查询=请求['query']
            引号=请求['quoted'] is True if 'quoted' in 请求 else False#真引号才抑制会话
            已下钻=请求['drilled'] if 'drilled' in 请求 else False
            信号=请求['signal']
            会话标识=会话['sessionId'] if isinstance(会话,dict) else 会话.sessionId

            if 会话面.binding(会话标识) is None:
                raise 引用错误('引用候选需要保留的会话 "'+str(会话标识)+'"')

            def 在持有内拉取(引用:object)->tuple:
                '历史打开之后再发现。任一边失败只让那一边变空'
                状态=引用.binding.session.读快照()
                if 状态.打开状态!='open':
                    if 状态.打开错误 is not None:
                        raise 状态.打开错误
                    raise 引用错误('会话 "'+str(会话标识)+'" 尚未打开')
                智能体=上下文.agents.获取(会话标识)
                try:
                    文件项=上下文.sessionFileReferences.列出文件引用(智能体,查询,信号)
                except Exception:
                    文件项=[]
                if 引号:
                    会话项=[]
                else:
                    try:
                        会话项=上下文.sessionReferenceResolver.列出候选(智能体,查询,None,信号)
                    except Exception:
                        会话项=[]
                return 文件项,会话项

            文件项,会话项=会话面.using(
                会话标识,
                {'source':'referenceCandidates','signal':信号},
                在持有内拉取,
            )
            标位置=引用面包屑工具.面包屑(查询,引号,已下钻) is None#没有页眉才在行上写父路径
            现在=当前毫秒()
            家=上下文.dshHomePath
            if callable(家):
                家=家()
            列表=会话面.list.取快照()['byId']
            #文件和文件夹在前
            行列表=[]
            for 候选 in 文件项:
                提及=文件提及工具.格式化文件提及(候选,引号)
                if 提及 is None:
                    continue
                路径=候选.路径
                斜杠=路径.rfind('/')
                名=路径[斜杠+1:]
                父='' if 斜杠<0 else 路径[:斜杠]
                目录=候选.种类=='directory'
                值={
                    'kind':'file',
                    'fileKind':候选.种类,
                    'label':名,
                    'mention':提及,
                }
                行={
                    'name':名+('/' if 目录 else ''),
                    'icon':'folder' if 目录 else 'file',
                    'section':'文件与文件夹',
                    'value':紧凑json编码(值),
                }
                if 标位置 and 父!='':
                    行['description']=父
                if 目录:
                    行['drill']=True
                行列表.append(行)
            包装=[]
            for 候选 in 会话项:
                标识=候选.会话标识
                摘要=列表[标识] if 标识 in 列表 else None
                if 摘要 is not None and 摘要.get('updatedAt') is not None:
                    更新=摘要['updatedAt']
                else:#列表没有活动时间就用候选自己的创建时间
                    更新=候选.创建时刻
                子项=摘要 is not None and 摘要.get('origin')=='subagent' and 摘要.get('parentId')==会话标识
                if 候选.展示标题 is not None:#展示标题优先
                    标签=候选.展示标题
                else:
                    标签=候选.标签
                分组='子智能体' if 子项 else '对话'
                分档=文本度量工具.相对时间(更新,现在)
                单位=分档['unit']
                数=分档['n']
                if 单位=='now':
                    年龄='刚刚'
                elif 单位=='minutes':
                    年龄=str(数)+'分钟'
                elif 单位=='hours':
                    年龄=str(数)+'小时'
                elif 单位=='days':
                    年龄=str(数)+'天'
                elif 单位=='months':
                    年龄=str(数)+'个月'
                else:
                    年龄=str(数)+'年'
                if 候选.同一工作区 is True:#已经在这个工作区，不再写一遍路径
                    位置=None
                elif 候选.工作目录 is None:
                    位置='（无工作目录）'
                else:
                    位置=工作区路径工具.缩写家目录路径(候选.工作目录,家)
                载荷={'kind':'session','label':标签,'mention':格式化会话引用提及(会话引用条目(标识,标签))}
                会话行={
                    'name':标签,
                    'description':年龄 if 位置 is None else 位置+' · '+年龄,
                    'icon':'session',
                    'section':分组,
                    'value':紧凑json编码(载荷),
                }
                包装.append(会话包装(子项=子项,行=会话行))
            #子智能体先于其余对话
            for 项 in 包装:
                if 项.子项:
                    行列表.append(项.候选行)
            for 项 in 包装:
                if not 项.子项:
                    行列表.append(项.候选行)
            return 行列表

        def 页眉(_会话:object,请求:dict)->list|None:
            '下钻才返回面包屑'
            引号=请求['quoted'] is True if 'quoted' in 请求 else False
            已下钻=请求['drilled'] if 'drilled' in 请求 else False
            return 引用面包屑工具.面包屑(请求['query'],引号,已下钻)

        def 选中(事件:dict)->dict|None:
            '目录下钻继续补全，文件和会话落成插入'
            候选=事件['candidate']
            动作=事件['action'] if 'action' in 事件 else None
            if 'value' not in 候选 or 候选['value'] is None:
                return None
            值=json.loads(候选['value'])
            #目录下钻让菜单继续；文件和会话才落成插入
            if 值['kind']=='file':
                if 值['fileKind']=='directory' and 动作=='drill':
                    return {'text':值['mention'],'continue':True}
                目录=值['fileKind']=='directory'
                return {
                    'insert':{
                        'source':'reference',
                        'ref':值['mention'],
                        'label':(值['label']+'/') if 目录 else 值['label'],
                        'appearance':'folder' if 目录 else 'file',
                        'clipboardText':值['mention'],
                    },
                }
            if 值['kind']=='session':
                return {
                    'insert':{
                        'source':'reference',
                        'ref':值['mention'],
                        'label':值['label'],
                        'appearance':'session',
                        'clipboardText':值['mention'],
                    },
                }
            return None

        def 打开引用(会话:object,引用:dict)->bool:
            '只打开文件外观。剥掉提及后按会话工作目录编址'
            if 引用.get('appearance')!='file':#文件夹和会话不在这里打开
                return False
            原文=引用['ref']
            if 原文.startswith('@"'):
                路径=原文[2:-1]#去掉 @" 和结尾引号
            else:
                路径=原文[1:]#去掉开头的 @
            会话标识=会话['sessionId'] if isinstance(会话,dict) else 会话.sessionId
            列表=会话面.list.取快照()['byId']
            摘要=列表[会话标识] if 会话标识 in 列表 else None
            工作目录=None if 摘要 is None else 摘要.get('cwd')
            上下文.sidebarRight.打开资源(工作区路径工具.文件地址为(会话标识,工作目录,路径))
            return True

        def 剪贴板文本(引用文本:str)->str:
            '剪贴板就是提及'
            return 引用文本

        def 序列化引用(引用文本:str,_信号:object=None)->str:
            '序列化不另造身份。同步返回提及'
            return 引用文本

        源={
            'trigger':'@',
            'name':'reference',
            'showGroupTitle':False,#不显示源级分组标题
            'candidates':列出候选,
            'header':页眉,
            'onPick':选中,
            'openReference':打开引用,
            'codec':{
                'clipboardText':剪贴板文本,
                'serialize':序列化引用,
            },
        }
        触发=上下文.inputTriggers

        def 登记源()->object:
            '登记 @ 引用源'
            return 触发.registerSource(源)

        上下文.副作用(登记源,'ui-reference: @ source')#源随插件拆掉

default=引用界面插件
