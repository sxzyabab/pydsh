'各处图片槽都画同一套图库。调用方没给标签时用这里的中文'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,img,span
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 灯箱样式模块
lazy from .异常 import 附件错误
lazy from .消息图 import 图库,图像规格,读图库规格,载入状态
lazy from .标注列表 import 灯箱标签
lazy from .样式_消息图 import 所有样式 as 图库样式

__all__=['消息图内容','消息图席','原图灯箱','默认标签']


def 默认标签()->dict:
    '没有调用方标签时用这套中文'
    def 具名打开(标签:str)->str:
        '缩略图的无障碍名带上图片名'
        return f'{标签}，点击查看原图'
    return {
        'image':'图片',
        'open':'查看原图',
        'openNamed':具名打开,
        'loading':'图片加载中…',
        'loadFailed':'图片加载失败，点击重试',
        'lightbox':灯箱标签(),
    }


################################ 原图灯箱 ################################

class 原图灯箱(div):
    '''整页遮罩、原图与关闭钮的一次描述。
    遮罩是固定定位，层级不依赖挂在哪一层，所以留在图库这一棵里。'''

    def __init__(自身,来源:str,替代:str,标签:dict,关闭:可调用):
        super().__init__({
            'class':'backdrop',
            'data-dsh-css':灯箱样式模块,
            'role':'dialog',
            'aria-modal':'true',
            'aria-label':标签.get('dialog',''),
            'tabindex':'-1',
            '键按下时':计算按键回调(关闭),
        },div({'class':'stage','data-dsh-css':灯箱样式模块},
            div({
                'class':'mask',
                'data-dsh-css':灯箱样式模块,
                'aria-hidden':'true',
                '指针按下时':计算点击回调(关闭),
            }),
            img({
                'class':'image',
                'data-dsh-css':灯箱样式模块,
                'src':来源,
                'alt':替代,
            }),
            button({
                'type':'button',
                'class':'close',
                'data-dsh-css':灯箱样式模块,
                'aria-label':标签.get('close',''),
                '被点击时':计算点击回调(关闭),
            },描边图标集.关闭描边({'size':16}))))


def 计算点击回调(关闭:可调用)->可调用:
    '点击遮罩或关闭钮都关闭'
    def 点击(_事件:object=None):
        '点一下'
        关闭()
    return 点击


def 计算按键回调(关闭:可调用)->可调用:
    'Escape 关闭'
    def 按键(事件:object):
        '只认 Escape'
        if 事件.key!='Escape':
            return
        事件.preventDefault()
        关闭()
    return 按键


################################ 图库内容 ################################

class 消息图内容(组件):
    '''官方图库。加载器由调用方授权，标签可以自带。

    图库这一棵每轮整批换掉；每张图的加载结果按身份留在实例上，
    点开的那一张在本组件描述末尾画成整页灯箱。'''
    __样式表__=图库样式
    必需份额=('images',)

    def __init__(自身,属性:dict):
        '读一次份额，加载结果与打开状态留到这一轮'
        super().__init__(属性)
        自身.规格=读图库规格(属性,默认标签())
        自身.载入表={}
        自身.打开=None

    def 渲染(自身)->object:
        '空列表只交一个空壳；否则把图列交给图库，点开的那张附在后面'
        自身.规格=读图库规格(自身.属性,默认标签())
        自身.同步载入()
        if len(自身.规格.图像列)==0:
            return span({},样式={'display':'contents'})
        子=[图库(自身.规格,自身.载入表,自身.点击_图片,自身.重试)]
        图像=自身.找图()
        if 图像 is not None:
            来源=自身.取源(图像)
            if 来源 is not None:
                子.append(原图灯箱(
                    来源,图像.显示名(自身.规格.标签),
                    自身.规格.标签.灯箱,自身.关闭))
        return span({},*子,样式={'display':'contents'})

    ################################ 加载 ################################

    def 同步载入(自身):
        '附件换了或第一次见才再读一次地址。预览臂不载'
        加载=自身.规格.加载器
        新表={}
        for 图 in 自身.规格.图像列:
            if 图.附件 == None:
                continue
            状态=自身.载入表.get(图.标识)
            if 状态 == None or 状态.附件 is not 图.附件:
                状态=载入状态(图.附件)
                自身.读地址(状态,加载)
            新表[图.标识]=状态
        自身.载入表=新表

    def 读地址(自身,状态:载入状态,加载:可调用|None):
        '一次加载，失败就留给重试。没有加载器是装配错误'
        if 加载 == None:
            raise 附件错误('图片槽缺少 loadImage')
        try:
            状态.已载=加载(状态.附件)
        except Exception:
            状态.错误=True

    ################################ 原图预览 ################################

    def 点击_图片(自身,标识:str):
        '点这一张。地址还没到就等载完那一轮再显示'
        自身.打开=标识
        自身.刷新()

    def 重试(自身,标识:str):
        '丢掉这一张的加载结果，下一轮重新读'
        if 标识 in 自身.载入表:
            del 自身.载入表[标识]
        自身.刷新()

    def 关闭(自身):
        '关掉原图'
        自身.打开=None
        自身.刷新()

    def 找图(自身)->图像规格|None:
        '当前打开的那一张，没打开或已经被换掉时返回 None'
        if 自身.打开 == None:
            return None
        for 图 in 自身.规格.图像列:
            if 图.标识==自身.打开:
                return 图
        return None

    def 取源(自身,图像:图像规格)->str|None:
        '预览臂直接用本地地址；耐久臂用加载结果'
        if 图像.预览地址 != None:
            return 图像.预览地址
        if 图像.标识 in 自身.载入表:
            return 自身.载入表[图像.标识].已载
        return None


################################ 图库席 ################################

class 消息图席(组件):
    '消息、轨迹和工具图片位都转到同一套图库工厂'
    __样式表__=图库样式
    必需份额=('images','renderFactorySlot')

    def 渲染(自身)->object:
        '工厂节点原样放进描述。工厂还没画出来就没有子节点'
        节点=自身.属性['renderFactorySlot'](
            'conversation.images.content',自身.工厂输入())
        if 节点 == None:
            return span({},样式={'display':'contents'})
        return span({},节点,样式={'display':'contents'})

    ################################ 工厂输入 ################################

    def 工厂输入(自身)->dict:
        '只把拥有方给的图片、加载器与布局交给工厂'
        属性=自身.属性
        入={'images':属性['images']}
        for 键 in ('loadImage','align','compact','thumbnail'):
            if 属性.get(键) != None:
                入[键]=属性[键]
        return 入
