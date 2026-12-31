'撰写栏上的草稿附件：文件卡、图片缩略图与原图预览'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,img,span
lazy from ..ui_基础界面组件 import 描边图标工具
lazy from ..ui_基础界面组件 import 组件
lazy from .异常 import 附件错误
lazy from .文件卡 import 关闭路径,读上传规格,读文件卡规格,文件卡,附件规格
lazy from .附件轨 import 附件轨,轨道标签
lazy from .消息图席 import 原图灯箱,默认标签
lazy from .样式_撰写附件 import 样式模块,所有样式 as 撰写样式
lazy from .样式_附件轨 import 所有样式 as 轨道样式
lazy from .样式_文件卡 import 所有样式 as 文件卡样式

__all__=['撰写附件','撰写规格','撰写动作','所有样式']

所有样式=撰写样式+轨道样式+文件卡样式


################################ 份额 ################################

@数据类(frozen=True)
class 撰写动作:
    '''撰写栏交给外部的三个回调。
    加入文件收 (文件列, 目录集合)；移除与重试只收附件标识。
    回调每轮都可能换，所以只存最新一份，不进渲染签名。
    '''
    加入文件:object
    移除附件:object
    重试上传:object


@数据类(frozen=True)
class 撰写规格:
    '''撰写栏这一轮要画的东西，渲染只读这些字段。
    attachments 的每一项由 读附件规格 补齐缺省；
    uploads 只保留这一轮文件附件的记录，没有记录的按上传中算。
    canAcceptDrop 只有 is True 才算可接收。
    dropLimits 原样留着，拖放邀请已删，留给后续装配判断。
    '''
    附件列:tuple
    上传表:dict
    可接受:bool
    限额:object
    动作:撰写动作


################################ 读外部数据 ################################

def 读撰写规格(属性:object)->撰写规格:
    '''外部份额只在这里读一次。
    attachments、canAcceptDrop、onAddFiles、onRemoveAttachment、
    uploads、onRetryFile 缺任何一个都抛 附件错误。
    '''
    if type(属性) is not dict:
        raise TypeError('撰写附件份额必须是 dict')
    for 键 in (
        'attachments','canAcceptDrop','onAddFiles',
        'onRemoveAttachment','uploads','onRetryFile',
    ):
        if 键 not in 属性 or 属性[键] == None:
            raise 附件错误('撰写附件份额缺少 '+键)
    附件列=[]
    for 项 in 属性['attachments']:
        附件列.append(读附件规格(项))
    上传源=属性['uploads']
    上传表={}
    for 附件 in 附件列:
        if 附件.种类=='file' and 附件.标识 in 上传源:
            上传表[附件.标识]=读上传规格(上传源[附件.标识])
    限额=None
    if 'dropLimits' in 属性:
        限额=属性['dropLimits']
    return 撰写规格(
        附件列=tuple(附件列),
        上传表=上传表,
        可接受=属性['canAcceptDrop'] is True,
        限额=限额,
        动作=撰写动作(
            加入文件=属性['onAddFiles'],
            移除附件=属性['onRemoveAttachment'],
            重试上传=属性['onRetryFile'],
        ),
    )


################################ 撰写附件 ################################

class 撰写附件(组件):
    '''草稿图片、待发送文件与原图预览。

    有草稿时画一条可横向滚动的轨，原图预览按打开状态接在同一棵描述末尾。
    '''
    __样式表__=所有样式
    必需份额=(
        'attachments','canAcceptDrop','onAddFiles','onRemoveAttachment',
        'uploads','onRetryFile',
    )

    def __init__(自身,属性:dict):
        '读一次份额，本地只留预览标识'
        super().__init__(属性)
        自身.规格=读撰写规格(属性)
        自身.预览标识=None

    ################################ 描述 ################################

    def 渲染(自身)->object:
        '有草稿时画轨，打开原图时再接一层灯箱'
        自身.规格=读撰写规格(自身.属性)
        子=[]
        if len(自身.规格.附件列)>0:
            子.append(自身.画轨())
        图=自身.预览附件()
        if 图 is not None and 图.预览地址!='':
            子.append(原图灯箱(
                图.预览地址,
                图.名字 if 图.名字!='' else '原图',
                默认标签()['lightbox'],
                自身.关闭预览,
            ))
        return span({},*子,样式={'display':'contents'})

    def 画轨(自身)->object:
        '外壳给撰写栏留白，里面才是可滚动的附件轨'
        项列=[]
        for 附件 in 自身.规格.附件列:
            项列.append(自身.画一项(附件))
        标签=轨道标签(
            组名='待发送附件',
            向左='向左滚动附件',
            向右='向右滚动附件',
        )
        return div({'class':'rail','data-dsh-css':样式模块},
            附件轨(项列,标签))

    def 画一项(自身,附件:附件规格)->object:
        '文件画文件卡，图片画缩略图和移除钮'
        if 附件.种类=='file':
            上传=读上传规格(None)
            if 附件.标识 in 自身.规格.上传表:
                上传=自身.规格.上传表[附件.标识]
            规格=读文件卡规格(
                附件,上传,
                自身.计算移除回调(附件.标识),
                自身.计算重试回调(附件.标识),
            )
            return 文件卡(规格)
        名字=附件.名字 if 附件.名字!='' else '待发送图片'
        缩略=button({
            'type':'button',
            'class':'thumbnail',
            'data-dsh-css':样式模块,
            'title':'查看原图',
            '被点击时':自身.计算打开回调(附件.标识),
        },img({'src':附件.预览地址,'alt':名字}))
        移除=button({
            'type':'button',
            'class':'remove',
            'data-dsh-css':样式模块,
            'aria-label':f'移除图片 {名字}',
            '被点击时':自身.计算移除回调(附件.标识),
        },描边图标工具.描边图标({'size':12},'0 0 16 16',list(关闭路径)))
        return div({
            'class':'imageItem',
            'data-dsh-css':样式模块,
        },缩略,移除)

    ################################ 回调 ################################

    def 计算移除回调(自身,标识:str)->可调用:
        '移除这一份。点击时读最新回调，不把当轮的字典捕获进来'
        def 移除(事件:object=None):
            自身.规格.动作.移除附件(标识)
        return 移除

    def 计算重试回调(自身,标识:str)->可调用:
        '重试这一份上传。只有失败的文件卡会挂上它'
        def 重试(事件:object=None):
            自身.规格.动作.重试上传(标识)
        return 重试

    def 计算打开回调(自身,标识:str)->可调用:
        '打开这一张的原图'
        def 打开(事件:object=None):
            自身.预览标识=标识
            自身.刷新()
        return 打开

    def 关闭预览(自身):
        '关掉当前原图'
        自身.预览标识=None
        自身.刷新()

    def 预览附件(自身)->附件规格|None:
        '当前预览的那一份，已经被移除时返回 None'
        if 自身.预览标识 == None:
            return None
        for 附件 in 自身.规格.附件列:
            if 附件.标识==自身.预览标识:
                return 附件
        return None
