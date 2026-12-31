'待发送文件卡：类型图标、名字、大小或上传状态、移除和重试'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 描边图标工具
lazy from ..ui_基础界面组件 import 文本度量工具
lazy from ..ui_基础界面组件 import 文件类型分类,文件类型字形
lazy from .样式_文件卡 import 样式模块,所有样式

__all__=[
    '附件规格','上传规格','文件卡标签','文件卡规格',
    '读附件规格','读上传规格','读文件卡规格','文件卡','所有样式',
]

关闭路径=(
    'M3.5 3.5L12.5 12.5',
    'M12.5 3.5L3.5 12.5',
)#移除钮的叉


################################ 份额 ################################

@数据类(frozen=True)
class 附件规格:
    '''撰写栏里的一份草稿附件，渲染只读这些字段。
    kind 只有 image 与 file 两种：图片带预览地址，文件只有原文件。
    name 取浏览器 File.name，空串表示浏览器没给名字；
    bytes 取 File.size，浏览器保证是数字。
    width 与 height 只有图片探到固有尺寸后才有。
    '''
    标识:str
    种类:str
    名字:str
    字节:int
    预览地址:str
    宽度:int|None
    高度:int|None


@数据类(frozen=True)
class 上传规格:
    '''一份文件的上传状态。
    没有记录时按上传中算：上传刚排队，还没有第一条进度。
    total 未知时没有进度条，进度为 None。
    '''
    状态:str
    已传:int
    总数:int|None

    @property
    def 进度(自身)->float|None:
        '已传占总数的比例，夹在 0 到 1。总数未知或非正时没有进度'
        if 自身.总数 == None or 自身.总数<=0:
            return None
        比值=自身.已传/自身.总数
        if 比值<0:
            return 0.0
        if 比值>1:
            return 1.0
        return 比值


@数据类(frozen=True)
class 文件卡标签:
    '文件卡上的固定文案。带文件名的两条无障碍名由元素按名字拼好'
    组名:str
    上传中:str
    失败:str


@数据类(frozen=True)
class 文件卡规格:
    '''一张待发送文件卡。名字已回退成「文件」，移除与重试都已绑好这一份。
    状态只有 uploading、ready、error 三种；进度只在上传中可能有。
    '''
    名字:str
    字节:int
    状态:str
    进度:float|None
    标签:文件卡标签
    移除:object
    重试:object|None


################################ 读外部数据 ################################

def 读附件规格(值:dict)->附件规格:
    '''一份草稿附件只在这里读一次。
    id、kind、file 必填，缺了抛 KeyError。
    previewUrl 缺席按没有预览；width 与 height 缺席按未知。
    '''
    文件=值['file']
    预览=值.get('previewUrl')
    宽=值.get('width')
    高=值.get('height')
    return 附件规格(
        标识=str(值['id']),
        种类=str(值['kind']),
        名字=str(文件.name),
        字节=int(文件.size),
        预览地址='' if 预览 is None else str(预览),
        宽度=None if 宽 is None else int(宽),
        高度=None if 高 is None else int(高),
    )


def 读上传规格(记录:object)->上传规格:
    '''一条上传记录只在这里读一次。
    记录为 None（还没排到）按上传中、已传 0。
    status 缺席按 uploading；loaded 缺席按 0；total 缺席按未知。
    '''
    if 记录 == None:
        return 上传规格(状态='uploading',已传=0,总数=None)
    态=记录.get('status')
    已传=记录.get('loaded')
    总数=记录.get('total')
    return 上传规格(
        状态='uploading' if 态 is None else str(态),
        已传=0 if 已传 is None else int(已传),
        总数=None if 总数 is None else int(总数),
    )


def 读文件卡规格(附件:附件规格,上传:上传规格,移除:object,重试:object)->文件卡规格:
    '''把附件与上传状态收成一张卡。
    只认 ready 与 uploading，其余状态一律按失败画，才给得出重试。
    名字为空时显示「文件」，移除与重试的无障碍名也用它。
    '''
    名字=附件.名字 if 附件.名字!='' else '文件'
    态='uploading'
    if 上传.状态=='ready':
        态='ready'
    elif 上传.状态!='uploading':
        态='error'
    进度=None
    if 态=='uploading':
        进度=上传.进度
    重试回调=None
    if 态=='error':
        重试回调=重试
    return 文件卡规格(
        名字=名字,
        字节=附件.字节,
        状态=态,
        进度=进度,
        标签=文件卡标签(
            组名='待发送文件',
            上传中='上传中…',
            失败='上传失败，点击重试',
        ),
        移除=移除,
        重试=重试回调,
    )


################################ 文件卡 ################################

class 文件卡(div):
    '一张待发送文件。上传中显示转圈和进度，失败后整卡正文可点重试'

    def __init__(自身,规格:文件卡规格):
        '按规格画图标、名字、状态和移除钮。渲染不读外部份额'
        失败=规格.状态=='error'
        if 规格.状态=='uploading':
            元=规格.标签.上传中
        elif 失败:
            元=规格.标签.失败
        else:
            段=[]
            扩展=文件类型分类.文件扩展名(规格.名字).upper()[:8]
            if 扩展!='':
                段.append(扩展)
            大小文=文本度量工具.文件大小文本(规格.字节)
            if 大小文!='':
                段.append(大小文)
            元=' '.join(段)

        #图标：上传中转圈，其余按扩展名给类型字形
        图标属性={'class':'icon','data-dsh-css':样式模块,'aria-hidden':'true'}
        if 规格.状态=='uploading':
            图标=span(图标属性,span({'class':'spinner','data-dsh-css':样式模块}))
        else:
            图标=span(图标属性,文件类型字形(路径=规格.名字))

        #正文：失败时整块可点重试，与移除钮分工
        正文属性={
            'class':['body','retry' if 失败 else None],
            'data-dsh-css':样式模块,
        }
        if 失败:
            正文属性['aria-label']=f'重试上传 {规格.名字}'
            正文属性['被点击时']=规格.重试
        else:
            正文属性['aria-label']=规格.标签.组名
        名子=[规格.名字]
        次子=[] if 元=='' else [元]
        正文=span(正文属性,
            span({'class':'name','data-dsh-css':样式模块},*名子),
            span({
                'class':['meta','metaFailed' if 失败 else None],
                'data-dsh-css':样式模块,
            },*次子),
        )

        #移除钮
        移除=button({
            'type':'button',
            'class':['remove','removeFailed' if 失败 else None],
            'data-dsh-css':样式模块,
            'aria-label':f'移除文件 {规格.名字}',
            '被点击时':规格.移除,
        },描边图标工具.描边图标({'size':12},'0 0 16 16',list(关闭路径)))

        #进度条：只有上传中才有，比例已知才定宽
        进度条属性={'class':'progressBar','data-dsh-css':样式模块}
        if 规格.进度 != None:
            进度条=span(进度条属性,样式={'宽度':str(规格.进度*100)+'%'})
        else:
            进度条=span(进度条属性)
        进度轨=span({
            'class':'progressTrack',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
            'hidden':规格.状态!='uploading',
        },进度条)

        super().__init__({
            'class':['card','failed' if 失败 else None],
            'data-dsh-css':样式模块,
            'title':规格.名字,
        },图标,正文,移除,进度轨)
