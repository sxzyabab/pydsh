'浮层的共用能力（按锚算 CSS 定位、造锚名、夹高度）与直接建在它上面的悬停提示、图像灯箱'
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import button,div,img,span
from ..组件 import 组件
from ..原语控件.状态与动效 import 快捷键组
from ..icons import 图标关闭描边常规
from ..样式_提示泡 import 样式模块,所有样式 as 提示泡样式表
from ..样式_图像灯箱 import 样式模块 as 灯箱样式模块,所有样式 as 图像灯箱样式表

__all__=[
    '摆位规格','新锚名','摆位样式','高度上限',
    '悬停提示','图像灯箱',
]

摆位序=0


#坐标全部由 CSS 锚点定位算：锚节点挂 anchor-name，浮层用 position-anchor 与 anchor() 取位。
#Python 不量矩形、不读视口、不听滚动：滚动与缩放由浏览器自己跟随。

@数据类(frozen=True)
class 摆位规格:
    '浮层摆位的取舍。数值单位是像素'
    锚点侧:str='bottom'
    对齐:str='start'
    纵向:str='start'#仅锚点侧为 right 时使用
    间隙:int=4
    边距:int=12#只管高度上限的视口留白
    翻转:bool=True#放不下时由 CSS 翻到另一侧
    最大高度:int|None=None#设计封顶；CSS 再按视口留白夹一次
    只管横向:bool=False#纵向由样式表叠放的浮层只交横向
    已居中:bool=False#样式表已横向居中，这里不再写 translate


def 新锚名(前缀='浮层'):
    '给这一层浮层造一个不重复的 CSS 锚名'
    global 摆位序
    摆位序=摆位序+1
    return '--dsh-'+前缀+'-'+str(摆位序)


def 高度上限(设计封顶,留白=24):
    '设计封顶与视口留白取小。左闭右开地夹住浮层高度'
    return f'min({设计封顶}px, calc(100dvh - {留白}px))'


def 摆位样式(规格,锚名):
    '浮层根要写的整份位置。两轴都给，复用节点时才不会和上一轮并存'
    样式={'position':'fixed','position-anchor':锚名}
    #右侧用横向锚，其余用上下锚
    if 规格.锚点侧=='right':
        if 规格.对齐=='end':
            样式['right']='anchor(right)'
        elif 规格.对齐=='center':
            样式['left']='anchor(center)'
        else:
            样式['left']='anchor(right)'
            样式['margin-left']=str(规格.间隙)+'px'
        if 规格.翻转:
            样式['position-try-fallbacks']='flip-inline'
    else:
        if 规格.对齐=='end':
            样式['right']='anchor(right)'
        elif 规格.对齐=='center':
            样式['left']='anchor(center)'
        else:
            样式['left']='anchor(left)'
        if 规格.锚点侧=='top':
            样式['bottom']='anchor(top)'
            样式['margin-bottom']=str(规格.间隙)+'px'
        else:
            样式['top']='anchor(bottom)'
            样式['margin-top']=str(规格.间隙)+'px'
        if 规格.翻转:
            样式['position-try-fallbacks']='flip-block'
    横移='-50%' if 规格.对齐=='center' and 规格.已居中 is False else '0'
    纵移='-50%' if 规格.锚点侧=='right' and 规格.纵向=='center' else '0'
    if 横移!='0' or 纵移!='0':
        样式['translate']=横移+' '+纵移
    if 规格.最大高度 is not None:
        样式['max-height']=高度上限(规格.最大高度,规格.边距*2)
    #没写到的边显式 auto
    if 规格.只管横向 is False:
        if 'top' not in 样式:
            样式['top']='auto'
        if 'bottom' not in 样式:
            样式['bottom']='auto'
    if 'left' not in 样式:
        样式['left']='auto'
    if 'right' not in 样式:
        样式['right']='auto'
    return 样式


方位表=('right','bottom','top')


class 悬停提示(组件):
    '锚旁弹出的说明。锚名由调用方给，位置由 CSS 锚点算，气泡跟着父级的描述树一起重建'
    __样式表__=提示泡样式表

    def 摆位(自身,方位,对齐):
        '这一份位置。锚名缺席时不写位置，交给样式表'
        锚名=自身.属性.get('锚名')
        if 锚名 is None:
            return None
        return 摆位样式(摆位规格(锚点侧=方位,对齐=对齐),锚名)

    def 渲染(自身):
        '一个气泡。收起时靠 data-shown 让样式表隐藏，不能用 hidden，否则量不到尺寸'
        属性=自身.属性
        标签=属性.get('标签')
        if callable(标签):
            标签=标签()
        文='' if 标签 is None else str(标签)
        键=list(属性['快捷键']) if 属性.get('快捷键') is not None else []
        方位=属性.get('方位')
        if 方位 not in 方位表:
            方位='right'
        对齐=属性.get('对齐')
        if 对齐 is None:
            对齐='center'
        子=[]
        if 文!='':
            子.append(span({'class':'label','data-dsh-css':样式模块},文))
        if len(键)>0:
            子.append(快捷键组(键,'tooltip'))
        return span({
            'class':'bubble',
            'data-dsh-css':样式模块,
            'role':'tooltip',
            'data-side':方位,
            'data-align':对齐,
            'data-has-shortcut':'true' if len(键)>0 else None,
            'data-shown':'true' if 属性.get('打开') is True and 属性.get('禁用') is not True else None,
        },*子,样式=自身.摆位(方位,对齐))



@数据类(frozen=True)
class 灯箱规格:
    '一轮灯箱的只读形状。labels 缺席按空表，close/dialog 缺席为空串'
    地址:str
    替代:str
    关闭名:str
    对话名:str
    关闭:可调用|None

    @classmethod
    def 从份额(类,份额):
        '外部份额只在这里读一次。labels 不是 dict 时抛 TypeError'
        地址=份额.get('src')
        替代=份额.get('alt')
        标签=份额.get('labels')
        if 标签 is None:
            标签={}
        if type(标签) is not dict:
            raise TypeError('图像灯箱的 labels 必须是 dict')
        关闭名=标签.get('close')
        对话名=标签.get('dialog')
        return 类(
            地址='' if 地址 is None else str(地址),
            替代='' if 替代 is None else str(替代),
            关闭名='' if 关闭名 is None else str(关闭名),
            对话名='' if 对话名 is None else str(对话名),
            关闭=份额.get('onClose'),
        )


class 图像灯箱(组件):
    '点缩略图后的原图预览。点遮罩或点关闭钮都会关'
    __样式表__=图像灯箱样式表

    def 渲染(自身):
        '整页遮罩、原图与关闭钮。整棵每轮重建'
        规格=灯箱规格.从份额(自身.属性)
        #三块装进同一层舞台
        蒙=div({
            'class':'mask',
            'data-dsh-css':灯箱样式模块,
            'aria-hidden':'true',
            '指针按下时':自身.点击_遮罩,
        })
        图=img({
            'class':'image',
            'data-dsh-css':灯箱样式模块,
            'src':规格.地址,
            'alt':规格.替代,
        })
        钮=button({
            'type':'button',
            'class':'close',
            'data-dsh-css':灯箱样式模块,
            'aria-label':规格.关闭名,
            '被点击时':自身.点击_关闭按钮,
        },图标关闭描边常规({'size':16}))
        return div({
            'class':'backdrop',
            'data-dsh-css':灯箱样式模块,
            'role':'dialog',
            'aria-modal':'true',
            'aria-label':规格.对话名,
            'tabindex':'-1',
            '键按下时':自身.按键,
        },div({'class':'stage','data-dsh-css':灯箱样式模块},蒙,图,钮))

    def 点击_遮罩(自身,_事件=None):
        '点击遮罩关闭'
        自身.关闭()

    def 点击_关闭按钮(自身,_事件=None):
        '点击关闭钮关闭'
        自身.关闭()

    def 关闭(自身):
        '把关闭交给打开方。没有回调就什么都不做'
        回调=灯箱规格.从份额(自身.属性).关闭
        if 回调 is not None:
            回调()

    def 按键(自身,事件):
        'Escape 关闭。焦点落进遮罩时这一记按键才到得了这里'
        if 事件.key!='Escape':
            return
        事件.preventDefault()
        自身.关闭()
