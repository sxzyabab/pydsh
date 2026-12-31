from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,text
lazy from ....样式工具 import 剪贴板工具
lazy from .....工具.线程调度 import 线程调度器#复制定时走进程内定时堆
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_渲染器 import 页面节点工具
lazy from ..卡片.消息铬 import 消息时钟
lazy from ..钩子.用日历日 import 本地日
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_消息项 import 样式模块,所有样式 as 消息样式
lazy from ..样式_消息图标动作 import 样式模块 as 动作模块,所有样式 as 动作样式

__all__=[
    '待插话泡','待提交泡','用户消息节点视图','用户消息行','所有样式',
]

所有样式=[*消息样式,*动作样式]
复制反馈毫秒=1000#复制成功后图标换回来的时间


class 用户内容拆分:
    '消息内容拆成文本、附件与其余块'
    @staticmethod
    def 内容拆分(内容:object)->dict:
        '文本拼起来。图片和文件进附件。其余留下'
        文本=[]
        附件=[]
        其余=[]
        for 块 in 内容 if type(内容) is list else []:
            if type(块) is not dict:
                其余.append(块)
                continue
            种类=块.get('type')
            附件体=块.get('attachment')
            if 种类=='text' and type(块.get('text')) is str:
                文本.append(块['text'])
            elif 种类=='image' and 附件体 is not None:
                附件.append({'type':'image','image':{'attachment':附件体}})
            elif 种类=='file' and 附件体 is not None:
                附件.append({'type':'file','file':附件体})
            else:
                其余.append(块)
        return {'text':''.join(文本),'attachments':附件,'rest':其余}


@数据类(frozen=True)
class 气泡规格:
    '消息气泡的只读形状。content 缺席无正文，预览附件替换拆分；引用与技能并进事实，time 仅数值，pending 与 echo 只认 True。'
    内容:object=None
    事实:object=None
    可交互:object=None
    待定:bool=False
    回显:bool=False
    时刻:object=None
    渲染字槽:object=None
    载图:object=None
    文本:str=''


class 气泡规格读取:
    '用户气泡份额的归一'
    @staticmethod
    def 读气泡规格(属性:dict)->气泡规格:
        '份额只在这里读一次，渲染只读字段'
        部分=用户内容拆分.内容拆分(属性['content'] if 'content' in 属性 else None)
        预览=属性['previewAttachments'] if 'previewAttachments' in 属性 else None
        附件=预览 if 预览 is not None else 部分['attachments']
        内容={'text':部分['text'],'attachments':附件,'extraBlocks':部分['rest']}
        引用=属性['referenceLabels'] if 'referenceLabels' in 属性 else None
        if 引用 is not None:
            内容['referenceLabels']=引用
        原事实=属性['facts'] if 'facts' in 属性 else None
        事实=dict(原事实) if type(原事实) is dict else {}
        if 引用 is not None:
            事实['sessionLabels']=引用
        技能=属性['skillNames'] if 'skillNames' in 属性 else None
        if 技能 is not None:
            事实['skillNames']=技能
        时刻=属性['time'] if 'time' in 属性 else None
        if type(时刻) is bool or type(时刻) not in (int,float):
            时刻=None
        字槽=属性['renderFactorySlot'] if 'renderFactorySlot' in 属性 else None
        return 气泡规格(
            内容=内容,
            事实=事实,
            可交互=属性['interactive'] if 'interactive' in 属性 else None,
            待定=bool(属性.get('pending')),
            回显=bool(属性.get('echo')),
            时刻=时刻,
            渲染字槽=字槽 if callable(字槽) else None,
            载图=属性['loadImage'] if 'loadImage' in 属性 else None,
            文本=部分['text'],
        )


class 用户风格泡(组件):
    '用户和插话共用的右对齐气泡。正文走用户内容工厂，动作行带复制与时钟'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#正文与时间从节点数据来

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，复制反馈留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已复制=False
        自身.定时=None

    def 规格源(自身)->dict:
        '交给 读气泡规格 的那一份。三种入口各自覆盖这里'
        return 自身.属性

    def 渲染(自身)->object:
        '正文一段，动作行一段，都排在右对齐的一列里'
        规格=气泡规格读取.读气泡规格(自身.规格源())
        内容=div({},*自身.计算内容(规格))
        动作=div({},*自身.计算动作(规格))
        return div({
            'class':'userRow',
            'data-dsh-css':样式模块,
            'data-pending-steering':'true' if 规格.待定 else None,
            'data-submission-echo':'true' if 规格.回显 else None,
        },内容,动作)

    def 计算内容(自身,规格:气泡规格)->list:
        '工厂输入里只放正文、事实与交互态'
        槽=规格.渲染字槽
        if not callable(槽):
            return []
        产出=槽('conversation.chat.user.content',{
            'content':规格.内容,
            'loadImage':规格.载图,
            'facts':规格.事实,
            'interactive':规格.可交互,
        })
        return 页面节点工具.收集节点(产出)

    def 计算动作(自身,规格:气泡规格)->list:
        '时钟在前，复制按钮在后'
        子=[]
        if 规格.时刻 is not None:
            钟=消息时钟.格式化消息时钟(规格.时刻,本地日.用日历日())
            子.append(span({
                'class':'timeStart',
                'data-dsh-css':动作模块,
            },text(钟)))
        文='复制成功' if 自身.已复制 else '复制'
        图=具名图标.勾16({}) if 自身.已复制 else 具名图标.复制16({})
        子.append(button({
            'type':'button',
            'class':'action',
            'data-dsh-css':动作模块,
            'aria-label':文,
            'title':文,
            '被点击时':自身.点击_复制按钮,
        },图))
        return [div({
            'class':'actions',
            'data-dsh-css':动作模块,
            'data-clock':'start',
        },*子)]

    def 点击_复制按钮(自身,事件:object=None):
        '写进剪贴板后换成勾，一秒后换回'
        if 自身.已复制:
            return
        if 剪贴板工具.写剪贴板(气泡规格读取.读气泡规格(自身.规格源()).文本) is False:
            return
        自身.已复制=True
        自身.刷新()
        自身.定时=线程调度器.排期(复制反馈毫秒,自身.还原)

    def 还原(自身):
        '复制反馈结束'
        自身.定时=None
        自身.已复制=False
        自身.刷新()

    def 拆除(自身):
        '撤掉复制反馈的定时器'
        定时=自身.定时
        自身.定时=None
        if 定时 is not None:
            定时()
        super().拆除()


class 待插话泡(用户风格泡):
    '宿主已经承认、还没落进转录的插话'

    def 规格源(自身)->dict:
        '待定标记，内容原样交给工厂'
        属性=自身.属性
        return {
            'content':属性['content'] if 'content' in 属性 else None,
            'renderFactorySlot':属性['renderFactorySlot'] if 'renderFactorySlot' in 属性 else None,
            'loadImage':属性['loadImage'] if 'loadImage' in 属性 else None,
            'pending':True,
        }


class 待提交泡(用户风格泡):
    '提交后、耐久消息出现前的本地回显'

    def 规格源(自身)->dict:
        '草稿文本加对象地址预览'
        #草稿文本先收成一段 content
        属性=自身.属性
        提交=属性['submission'] if type(属性.get('submission')) is dict else {}
        原文本=提交.get('text')
        文本=原文本 if type(原文本) is str else ''
        内容=[] if 文本=='' else [{'type':'text','text':文本}]

        #图片带预览地址，其余按文件
        预览=[]
        原始附件列=提交.get('attachments')
        for 附件 in 原始附件列 if type(原始附件列) is list else []:
            if type(附件) is not dict:
                continue
            值=附件.get('value') if type(附件.get('value')) is dict else {}
            种类=附件.get('type')
            if 种类=='image':
                图={'url':值.get('previewUrl')}
                if 值.get('name') is not None:
                    图['name']=值['name']
                if 值.get('width') is not None:
                    图['width']=值['width']
                if 值.get('height') is not None:
                    图['height']=值['height']
                预览.append({'type':'image','image':{'preview':图}})
            else:
                预览.append({'type':'file','file':值})

        #这一拍是回显，插话位置算待定
        return {
            'content':内容,
            'previewAttachments':预览,
            'renderFactorySlot':属性.get('renderFactorySlot'),
            'loadImage':属性.get('loadImage'),
            'pending':提交.get('placement')=='steering',
            'echo':True,
            'time':提交.get('time'),
        }


class 用户消息节点视图(用户风格泡):
    '用户消息和已接纳插话'

    def 规格源(自身)->dict:
        '可交互，并带上消息时间'
        属性=自身.属性
        节点=属性['node'] if type(属性.get('node')) is dict else {}
        数据=节点['data'] if type(节点.get('data')) is dict else {}
        源={
            'content':数据.get('content'),
            'interactive':True,
            'renderFactorySlot':属性.get('renderFactorySlot'),
            'loadImage':属性.get('loadImage'),
            'time':数据.get('time'),
        }
        if 数据.get('referenceLabels') is not None:
            源['referenceLabels']=数据['referenceLabels']
        if 数据.get('skillNames') is not None:
            源['skillNames']=数据['skillNames']
        return 源


用户消息行=用户消息节点视图#旧名
