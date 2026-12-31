from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,text
lazy from ....ui_基础界面组件 import 具名图标,描边图标集
lazy from ....ui_基础界面组件 import Markdown文本
lazy from ....ui_基础界面组件 import 组件
lazy from ...markdown标签 import 标签表
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_消息项 import 样式模块,所有样式

__all__=['压缩项','所有样式']


@数据类(frozen=True)
class 压缩规格:
    '历史压缩标记的只读形状。node 缺席不能展开。摘要按计数、补位、可展、不可用取第一个有值的。'
    标题:str='上下文已压缩'
    摘要:str=''
    可展:bool=False
    正文:str|None=None
    计数:object=None
    令牌:object=None
    回退:object=None


class 压缩摘要文:
    '压缩摘要的说明文字'
    @staticmethod
    def 摘要文(规格:压缩规格)->str:
        '有计数就写完成文字，否则用命令结算或不可用'
        if 规格.计数 is not None and 规格.令牌 is not None:
            return (
                '已压缩 '+str(规格.计数)+' 条历史记录（约 '
                +str(规格.令牌)+' tokens）'
            )
        if type(规格.回退) is str:
            return 规格.回退
        if 规格.可展:
            return '在侧栏查看压缩摘要'
        return '摘要不可用：预览服务不可用，或摘要记录缺失、为空或无效。'


class 压缩规格读取:
    '历史压缩标记份额的归一'
    @staticmethod
    def 读压缩规格(属性:dict)->压缩规格:
        '份额只在这里读一次，渲染只读字段'
        节点=属性.get('node')
        if type(节点) is not dict:
            节点={}
        可展='summary' in 节点 and 节点['summary'] is not None
        原正文=节点.get('summary')
        正文=原正文 if type(原正文) is str else None
        原题=属性.get('title')
        标题=原题 if type(原题) is str else '上下文已压缩'
        回退=属性.get('fallbackSummary')
        规格=压缩规格(
            标题=标题,
            可展=可展,
            正文=正文 if 可展 else None,
            计数=节点.get('shadowedItemCount'),
            令牌=节点.get('shadowedTokenCount'),
            回退=回退,
        )
        return 压缩规格(
            标题=规格.标题,
            摘要=压缩摘要文.摘要文(规格),
            可展=规格.可展,
            正文=规格.正文,
            计数=规格.计数,
            令牌=规格.令牌,
            回退=规格.回退,
        )


class 压缩项(组件):
    '历史压缩标记。当前窗口有摘要才能展开'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#压缩记录从节点数据来

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，开合留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开=False

    def 规格源(自身)->dict:
        '交给 读压缩规格 的那一份。节点视图覆盖这里'
        return 自身.属性

    def 翻译(自身)->可调用:
        '没有文字表时返回键'
        翻译=自身.属性.get('t')
        if callable(翻译):
            return 翻译

        def 翻译(键:str,参数:object=None)->str:
            '没有文字表时返回键'
            return 键

        return 翻译

    def 子组件(自身)->tuple:
        '展开时带一份摘要正文。收起时没有这一格'
        规格=压缩规格读取.读压缩规格(自身.规格源())
        if not 自身.展开 or 规格.正文 is None:
            return ()
        return (('正文',Markdown文本,{
            'text':规格.正文,
            'labels':标签表.markdown标签(自身.翻译()),
        }),)

    def 渲染(自身)->object:
        '箭头、标题、摘要，展开后再挂正文'
        #箭头方向跟着当前是展开还是收起
        规格=压缩规格读取.读压缩规格(自身.规格源())
        打开=规格.可展 and 自身.展开
        箭头态='expanded' if 打开 else 'collapsed'
        箭头=描边图标集.下箭头({}) if 打开 else 具名图标.右chevron14({})
        前导=span({
            'class':'compactionLeading',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },
            span({
                'class':'compactionContextIcon',
                'data-dsh-css':样式模块,
                'data-compaction-icon':'context',
            },具名图标.接口14({})),
            span({
                'class':'compactionDisclosureIcon',
                'data-dsh-css':样式模块,
                'data-compaction-disclosure':箭头态,
            },箭头))

        #没有摘要就禁用，有摘要才接点击
        钮属性={
            'type':'button',
            'class':'compactionButton',
            'data-dsh-css':样式模块,
        }
        if 规格.可展:
            钮属性['aria-expanded']='true' if 打开 else 'false'
            钮属性['被点击时']=自身.切换
        else:
            钮属性['disabled']=True
        钮=button(钮属性,
            前导,
            span({'class':'compactionTitle','data-dsh-css':样式模块},
                text(规格.标题)),
            span({
                'class':'compactionSep',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            }),
            span({'class':'compactionSummary','data-dsh-css':样式模块},
                text(规格.摘要)))

        #这一轮正文坑还在才挂上
        子=[钮]
        正文坑=自身.取坑('正文')
        if 打开 and 正文坑 != None:
            子.append(div({'class':'compactionBody','data-dsh-css':样式模块},正文坑))
        return div({'class':'compactionRow','data-dsh-css':样式模块},*子)

    def 切换(自身,事件:object=None):
        '有摘要才翻转'
        if not 压缩规格读取.读压缩规格(自身.规格源()).可展:
            return
        自身.展开=not 自身.展开
        自身.刷新()
