'历史图片和提交回声的预览。单图按长边适配，多图用方砖'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,img,span
lazy from ..ui_基础界面组件 import 描边图标工具,描边图标集
lazy from .标注列表 import 灯箱标签
lazy from .样式_消息图 import 样式模块,所有样式

__all__=[
    '图像规格','图像标签','图库规格','载入状态',
    '读图像规格','读图像标签','读图库规格','图库','消息图','所有样式',
]

刷新路径=(
    'M14.5001 8C14.5 9.28552 14.1188 10.5422 13.4045 11.611C12.6903 12.6799 11.6752 13.5129 10.4875 14.0049C9.29982 14.4968 7.99295 14.6255 6.73212 14.3747C5.4713 14.124 4.31314 13.505 3.4041 12.596C2.49514 11.687 1.87614 10.5288 1.62537 9.26798C1.37459 8.00716 1.50331 6.70028 1.99525 5.51261C2.48719 4.32494 3.32025 3.30981 4.3891 2.59557C5.45795 1.88134 6.71458 1.50008 8.0001 1.5C9.9001 1.5 11.7001 2.3 13.0001 3.6L14.5001 5.1',
    'M14.4999 1.5V5.1H10.8999',
)#失败缩略图上的重试图标

单图长边=240#DeepSeek Chat 的单图规则：长边 240
单图最扁=0.25#再扁就按这个比例裁
单图最长=4#再长就按这个比例裁


################################ 份额 ################################

@数据类(frozen=True)
class 图像规格:
    '''图库里的一张图。
    耐久臂有附件引用，要授权加载器才拿得到地址；预览臂只有本地地址。
    标识按附件号或预览地址加序号拼成，同一张图重复出现也不串状态。
    标签只来自 attachment 臂的 label，名字来自预览或附件引用。
    '''
    标识:str
    附件:dict|None
    预览地址:str|None
    名字:str
    标签:str
    宽度:int|None
    高度:int|None

    def 显示名(自身,标签:图像标签)->str:
        '标签优先，其次预览或附件名，最后用标签表里的「图片」'
        if 自身.标签!='':
            return 自身.标签
        if 自身.名字!='':
            return 自身.名字
        return 标签.图片


@数据类(frozen=True)
class 图像标签:
    '''图库上的固定文案与灯箱标签。
    具名打开 是调用方给的「带名字的打开提示」，缺席时缩略图没有无障碍名。
    '''
    图片:str
    打开:str
    加载中:str
    加载失败:str
    具名打开:object|None
    灯箱:dict


@数据类(frozen=True)
class 图库规格:
    '''图库这一轮的全部输入，渲染只读这些字段。
    变体只有 single、tile、thumbnail 三种，由 compact 与图片数决定。
    加载器 是调用方授权的地址加载器，预览臂用不到。
    '''
    图像列:tuple
    变体:str
    对齐:str
    标签:图像标签
    加载器:object|None


@数据类(frozen=True)
class 适配:
    '单图的显示盒与裁剪锚点'
    显示宽度:int
    显示高度:int
    裁剪锚点:str


class 载入状态:
    '一张耐久图这一代的加载结果。附件换了就整份换新'

    def __init__(自身,附件:dict):
        '记下要加载的引用，结果留到读地址之后'
        自身.附件=附件
        自身.已载=None
        自身.错误=False


################################ 读外部数据 ################################

def 读图像规格(值:dict,序号:int)->图像规格:
    '''一条图槽份额只在这里读一次。
    attachment 臂：attachment 必填，label 缺席按空串，
    名字与宽高取自附件引用，宽高缺席按未知。
    preview 臂：preview 与它的 url 必填，name、width、height 缺席按未知。
    两臂都没有时抛 KeyError。
    '''
    if 'attachment' in 值:
        附件=值['attachment']
        标签=值.get('label')
        名字=附件.get('name')
        return 图像规格(
            标识=str(附件['attachmentId'])+':'+str(序号),
            附件=附件,
            预览地址=None,
            名字='' if 名字 is None else str(名字),
            标签='' if 标签 is None else str(标签),
            宽度=附件.get('width'),
            高度=附件.get('height'),
        )
    预览=值['preview']
    地址=str(预览['url'])
    名字=预览.get('name')
    return 图像规格(
        标识=地址+':'+str(序号),
        附件=None,
        预览地址=地址,
        名字='' if 名字 is None else str(名字),
        标签='',
        宽度=预览.get('width'),
        高度=预览.get('height'),
    )


def 读图像标签(源:object)->图像标签:
    '''一份标签只在这里读一次。
    源不是 dict 时抛 TypeError；缺席的文本键是空串；
    lightbox 缺席时用共用的中文；openNamed 缺席时记为没有。
    '''
    if type(源) is not dict:
        raise TypeError('图库的 labels 必须是 dict')
    灯箱=源.get('lightbox')
    if type(灯箱) is not dict:
        灯箱=灯箱标签()
    return 图像标签(
        图片=取文本(源,'image'),
        打开=取文本(源,'open'),
        加载中=取文本(源,'loading'),
        加载失败=取文本(源,'loadFailed'),
        具名打开=源.get('openNamed'),
        灯箱=灯箱,
    )


def 取文本(源:dict,键:str)->str:
    '取一条标签文本。缺席或为 None 时是空串'
    值=源.get(键)
    return '' if 值 is None else str(值)


def 读图库规格(属性:object,缺省标签:dict)->图库规格:
    '''外部份额只在这里读一次。
    images 缺席或为 None 时是空元组；不是 list 或 tuple 时抛 TypeError。
    compact 与 thumbnail 只有 is True 才算；align 缺席时是空串。
    labels 缺席时用传进来的缺省标签；loadImage 缺席记为没有。
    '''
    if type(属性) is not dict:
        raise TypeError('图库份额必须是 dict')
    原始=属性.get('images')
    if 原始 is None:
        图列=()
    elif type(原始) in (list,tuple):
        图列=tuple(读图像规格(项,序号) for 序号,项 in enumerate(原始))
    else:
        raise TypeError('图库的 images 必须是 list 或 tuple')
    对齐=属性.get('align')
    if 属性.get('thumbnail') is True:
        变体='thumbnail'
    elif 属性.get('compact') is True or len(图列)>1:
        变体='tile'
    else:
        变体='single'
    源标签=属性.get('labels')
    if 源标签 is None:
        源标签=缺省标签
    加载器=属性.get('loadImage')
    return 图库规格(
        图像列=图列,
        变体=变体,
        对齐='' if 对齐 is None else str(对齐),
        标签=读图像标签(源标签),
        加载器=加载器,
    )


################################ 单图适配 ################################

def 取适配(图:图像规格)->适配:
    '''单图的显示盒。宽高未知时按 240 正方形裁，由调用方决定是否用。
    比例夹在 0.25 到 4，超出的部分被 object-fit: cover 裁掉；
    很窄的图留住顶部，很宽的图留住左边。
    '''
    if 图.宽度 == None or 图.高度 == None:
        return 适配(显示宽度=单图长边,显示高度=单图长边,裁剪锚点='center')
    自然=图.宽度/图.高度
    比例=min(单图最长,max(单图最扁,自然))
    if 比例>=1:
        盒宽=单图长边
        盒高=单图长边/比例
    else:
        盒宽=单图长边*比例
        盒高=单图长边
    缩放=min(1,图.宽度/盒宽,图.高度/盒高)
    if 自然<单图最扁:
        锚='center top'
    elif 自然>单图最长:
        锚='left center'
    else:
        锚='center'
    return 适配(
        显示宽度=max(1,int(盒宽*缩放+0.5)),
        显示高度=max(1,int(盒高*缩放+0.5)),
        裁剪锚点=锚,
    )


################################ 图库 ################################

class 图库(div):
    '按变体排一串图。每张图的加载结果按标识从表里取'

    def __init__(自身,规格:图库规格,载入表:dict,点开:可调用,重试:可调用):
        '空列表也照样成块，由拥有方决定要不要显示'
        子=[]
        for 图像 in 规格.图像列:
            状态=None
            if 图像.标识 in 载入表:
                状态=载入表[图像.标识]
            子.append(消息图(
                图像,规格.变体,状态,规格.标签,
                自身.计算点开(图像,点开),自身.计算重试(图像,重试),
            ))
        属性={'class':'gallery','data-dsh-css':样式模块}
        if 规格.对齐!='':
            属性['data-align']=规格.对齐
        super().__init__(属性,*子)

    def 计算点开(自身,图像:图像规格,点开:可调用)->可调用:
        '这一张的打开回调。标识在画的时候已经定下'
        def 打开(事件:object=None):
            点开(图像.标识)
        return 打开

    def 计算重试(自身,图像:图像规格,重试:可调用)->可调用:
        '这一张的重试回调'
        def 再试(事件:object=None):
            重试(图像.标识)
        return 再试


class 消息图(button):
    '''一颗图：失败可重试，有地址可点开，加载中显示转圈或占位字。

    预览臂没有加载状态，本地地址直接显示；耐久臂的地址来自授权加载器。
    '''

    def __init__(自身,图像:图像规格,变体:str,状态:载入状态|None,标签:图像标签,点开:object,重试:object):
        '按变体与加载结果画。样式只在单图臂按适配尺寸定宽高'
        源=None
        if 图像.预览地址 != None:
            源=图像.预览地址
        elif 状态 != None:
            源=状态.已载
        错误=状态 != None and 状态.错误
        显示名=图像.显示名(标签)
        加载缩略=变体=='thumbnail' and 源 == None
        样式=None
        适配=None
        if 变体=='single':
            适配=取适配(图像)
            样式={'宽度':str(适配.显示宽度)+'px','高度':str(适配.显示高度)+'px'}

        #失败臂：缩略图给重试图标，其余给一句失败文案
        if 错误:
            属性={
                'type':'button',
                'class':'error',
                'data-dsh-css':样式模块,
                'data-variant':变体,
                '被点击时':重试,
            }
            子=[]
            if 变体=='thumbnail':
                属性['title']=标签.加载失败
                属性['aria-label']=标签.加载失败
                子.append(span({'aria-hidden':'true'},
                    描边图标工具.描边图标({'size':16},'0 0 16 16',list(刷新路径))))
            else:
                子.append(标签.加载失败)
            super().__init__(属性,*子,样式=样式)
            return

        #正常臂
        属性={
            'type':'button',
            'class':'frame',
            'data-dsh-css':样式模块,
            'data-variant':变体,
            '被点击时':点开,
        }
        if 加载缩略:
            属性['title']=标签.加载中
            属性['aria-label']=标签.加载中
            属性['aria-busy']='true'
        else:
            属性['title']=标签.打开
            if 标签.具名打开 != None:
                属性['aria-label']=标签.具名打开(显示名)
        if 源 == None:
            等待属性={'class':'loading','data-dsh-css':样式模块}
            等待子=[]
            if 加载缩略:
                等待属性['aria-hidden']='true'
                转=描边图标集.加载描边({'class':'spinner'})
                转.属性['data-dsh-css']=样式模块#模块选择器要落在这颗 svg 上
                等待子.append(转)
            if len(等待子)>0:
                子=[span(等待属性,*等待子)]
            else:
                子=[span(等待属性,标签.加载中)]
        else:
            图属性={'src':str(源),'alt':显示名}
            图样式=None if 适配 == None else {'对象位置':适配.裁剪锚点}
            子=[img(图属性,样式=图样式)]
        super().__init__(属性,*子,样式=样式)
