'浏览器正文的界面描述：工具栏、地址盒、恢复区、占位、刷新说明与视口坑位'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,form,input,p,section,span,text
lazy from pywebbridge.元素.SVG import svg
lazy from ...样式工具 import 元素造件工具
lazy from ...ui_基础界面组件 import path
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 按钮
lazy from ...ui_基础界面组件 import 摆位规格
lazy from ...ui_基础界面组件 import 提示泡样式模块
lazy from .浏览器呈现形式 import 样式模块
if 仅类型检查:
    from .浏览器规格 import 浏览器规格

__all__=['浏览器体渲染']

盾牌路径='M6.80132 2.14853C7.70663 1.80917 8.70422 1.80919 9.60952 2.14859L14.1296 3.84317V7.11961C14.1296 11.6089 10.7615 13.5975 8.20543 14.5779C5.64931 13.5975 2.28052 11.6089 2.28052 7.11961V3.84317L6.80132 2.14853Z'
沙箱勾路径='M12.1654 5.7552L8.9447 9.41475C8.73044 9.65816 8.53628 9.8804 8.35774 10.0423C8.1713 10.2114 7.94235 10.3717 7.64016 10.4254C7.48207 10.4535 7.32 10.4552 7.16151 10.4294C6.85843 10.3801 6.62728 10.2223 6.43836 10.0559C6.25752 9.89653 6.06037 9.67732 5.84264 9.43705L4.72925 8.20897L5.63557 7.38707L6.74897 8.61594C6.98603 8.87755 7.12974 9.03533 7.24673 9.13839C7.31033 9.19443 7.34485 9.21476 7.35823 9.22122C7.38068 9.22484 7.40352 9.22515 7.42593 9.22122C7.40522 9.22502 7.42893 9.23294 7.53583 9.136C7.65132 9.03126 7.79316 8.87139 8.02643 8.60638L11.2479 4.94763L12.1654 5.7552Z'
沙箱叉路径='M10.6074 4.40278L8.00975 6.99973L10.6074 9.59739L9.59736 10.6074L6.9997 8.00978L4.40274 10.6074L3.3927 9.59739L5.98966 6.99973L3.3927 4.40278L4.40274 3.39273L6.9997 5.98969L9.59736 3.39273L10.6074 4.40278Z'


################################ 正文 ################################

class 浏览器体渲染:
    '工具栏、地址盒、恢复区、占位与视口坑位的描述。混入 浏览器体，规格由它的 归一本轮 交出'

    def 渲染(自身)->object:
        '这一轮的一棵描述。份额读不出与桥不可用各成一屏，其余是工具栏加内容'
        规格=自身.归一本轮()
        if 规格 is None:
            return 失败面('页面加载失败：'+自身.失败文)
        if 规格.桥错误文 is not None:
            return 失败面(规格.桥错误文)
        #失败面在上面返回了，这里才是工具栏和内容
        return div(
            {'class':'root','data-dsh-css':样式模块},
            工具栏(
                规格=规格,
                刷新锚名=自身.刷新锚名,
                刷新悬停=自身.刷新悬停,
                地址值=自身.地址值,
                外部址=自身.外部址,
                地址输入=自身.地址输入,
                提交地址=自身.提交地址,
                点击刷新=自身.点击_刷新按钮,
                进入刷新=自身.进入刷新钮,
                离开刷新=自身.离开刷新钮,
                点击后退=自身.点击_后退按钮,
                点击前进=自身.点击_前进按钮,
                点外部=自身.点外部,
                点击沙箱=自身.点击_沙箱按钮,
            ),
            沙箱警告(规格.沙箱开启),
            错误提示(规格.错误文),
            地址失败提示(规格.地址失败),
            内容区(
                规格=规格,
                视口标识=自身.视口标识,
                点击恢复=自身.点击_恢复按钮,
            ),
            刷新提示(规格.刷新提示,自身.刷新锚名,自身.刷新悬停),
            p({
                'class':'limit',
                'data-dsh-css':样式模块,
                'hidden':规格.未知 is not True,
            },text('页面已跳转；当前载体无法读取新的 URL。')),
        )


class 失败面(div):
    '份额读不出或桥不可用的那一屏说明'

    def __init__(自身,文字:str):
        super().__init__(
            {'class':'root','data-dsh-css':样式模块},
            div({
                'class':'failure',
                'role':'status',
                'data-dsh-css':样式模块,
            },text(文字)),
        )


class 沙箱警告(div):
    '沙箱限制被关掉时的那一条警示'

    def __init__(自身,沙箱开启:object):
        警告文='沙箱限制已关闭；页面可以导航顶层应用，并使用下载、模态对话框与输入锁定。'
        super().__init__({
            'class':'sandboxWarning',
            'data-dsh-css':样式模块,
            'role':'status',
            'hidden':沙箱开启 is not False,
        },text(警告文))


class 错误提示(div):
    '帧加载失败的一句'

    def __init__(自身,错误文:str|None):
        super().__init__({
            'class':'failure',
            'data-dsh-css':样式模块,
            'role':'status',
            'hidden':错误文 is None,
        },text(错误文 if 错误文 is not None else ''))


class 地址失败提示(div):
    '地址栏下面那一句'

    def __init__(自身,地址失败:str|None):
        super().__init__({
            'class':'failure',
            'data-dsh-css':样式模块,
            'role':'alert',
            'hidden':地址失败 is None,
        },text(地址失败 if 地址失败 is not None else ''))


class 工具按钮(button):
    '工具栏上的图标按钮。额外属性随其余属性一起写进描述'

    def __init__(自身,按钮文字:str,图标:object,额外:dict|None=None):
        属性={
            'type':'button',
            'class':'tool',
            'data-dsh-css':样式模块,
            'aria-label':按钮文字,
            'title':按钮文字,
        }
        if 额外 is not None:
            for 键名,取值 in 额外.items():
                属性[键名]=取值
        if 图标 is None:
            super().__init__(属性)
            return
        super().__init__(属性,图标)


class 刷新按钮(button):
    '刷新钮。锚名由实例算定，说明气泡按同一个名字定位'

    def __init__(自身,规格:浏览器规格,刷新锚名:str,点击刷新:可调用,进入刷新:可调用,离开刷新:可调用):
        super().__init__({
            'type':'button',
            'class':'tool',
            'data-dsh-css':样式模块,
            'aria-label':'刷新',
            'aria-keyshortcuts':规格.刷新无障碍,
            'disabled':not 规格.有目标,#没有可刷的地址时按下去没有意义
            '被点击时':点击刷新,
            '指针进入时':进入刷新,
            '指针离开时':离开刷新,
        },具名图标.刷新16({}),样式={'anchor-name':刷新锚名})


class 刷新提示(span):
    '刷新钮旁的说明。开合由父级自己的悬停状态决定，所以它是描述不是子组件'

    def __init__(自身,提示语:str,刷新锚名:str,刷新悬停:bool):
        super().__init__({
            'class':'bubble',
            'data-dsh-css':提示泡样式模块,
            'role':'tooltip',
            'data-side':'bottom',
            'data-align':'center',
            'data-shown':'true' if 刷新悬停 else None,
        },
            span({'class':'label','data-dsh-css':提示泡样式模块},text(提示语)),
            样式=摆位规格(锚点侧='bottom',对齐='center').定位样式(刷新锚名),
        )


class 地址盒(div):
    '输入框、已变化字样与前往按钮'

    def __init__(自身,规格:浏览器规格,地址值:str,地址输入:可调用):
        地址属性={
            'class':元素造件工具.拼类(
                'address',
                'addressUnknown' if 规格.未知 else '',
            ),
            'data-dsh-css':样式模块,
            'aria-label':'输入 HTTP(S) 地址',
            'placeholder':'输入 HTTP(S) 地址',
            'spellcheck':'false',
            'value':地址值,
            '输入中时':地址输入,
        }
        前往=button({
            'type':'submit',
            'class':'tool addressGo',
            'data-dsh-css':样式模块,
            'aria-label':'前往',
        },具名图标.链接16({}))
        super().__init__(
            {'class':'addressBox','data-dsh-css':样式模块},
            input(地址属性),
            span({
                'class':'addressChanged',
                'data-dsh-css':样式模块,
                'hidden':规格.未知 is not True,
            },text('URL 已变化')),
            前往,
        )


class 外部按钮(button):
    '在系统浏览器里打开当前地址'

    def __init__(自身,外部址:str|None,点外部:可调用):
        super().__init__({
            'type':'button',
            'class':'tool',
            'data-dsh-css':样式模块,
            'aria-label':'在系统浏览器中打开',
            'title':'在系统浏览器中打开',
            'disabled':外部址 is None,
            '被点击时':点外部,
        },具名图标.右上14({'size':14}))


class 沙箱按钮(button):
    '只有载体提供沙箱开关时才出现'

    def __init__(自身,规格:浏览器规格,点击沙箱:可调用):
        if 规格.沙箱开启 is None:
            super().__init__({
                'type':'button',
                'class':'tool',
                'data-dsh-css':样式模块,
                'hidden':True,
            })
            return
        已开=规格.沙箱开启 is True
        if 已开:
            文='关闭沙箱限制'
            类名='tool'
        else:
            文='恢复沙箱限制'
            类名='tool sandboxOff'
        记属性={'fill':'currentColor'}
        if 已开:
            记属性['d']=沙箱勾路径
        else:
            记属性['d']=沙箱叉路径
            记属性['transform']='translate(1.2 0.8)'
        图=svg({
            'width':'15',
            'height':'15',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
        },
            path({
                'd':盾牌路径,
                'stroke':'currentColor',
                'strokeWidth':'1',
                'strokeLinejoin':'round',
            }),
            path(记属性),
        )
        super().__init__({
            'type':'button',
            'class':类名,
            'data-dsh-css':样式模块,
            'aria-label':文,
            'title':文,
            'aria-pressed':'false' if 已开 else 'true',
            '被点击时':点击沙箱,
        },图)


class 工具栏(form):
    '后退、前进、刷新、地址盒、外部打开与沙箱'

    def __init__(自身,规格:浏览器规格,刷新锚名:str,刷新悬停:bool,地址值:str,外部址:str|None,地址输入:可调用,
            提交地址:可调用,点击刷新:可调用,进入刷新:可调用,离开刷新:可调用,点击后退:可调用,点击前进:可调用,点外部:可调用,点击沙箱:可调用):
        后退=工具按钮(
            '后退',
            具名图标.左chevron14({}),
            {'disabled':not 规格.可后退,'被点击时':点击后退},
        )
        前进=工具按钮(
            '前进',
            具名图标.右chevron14({}),
            {'disabled':not 规格.可前进,'被点击时':点击前进},
        )
        super().__init__({
            'class':'toolbar',
            'data-dsh-css':样式模块,
            '被提交时':提交地址,
        },
            后退,
            前进,
            刷新按钮(规格,刷新锚名,点击刷新,进入刷新,离开刷新),
            地址盒(规格,地址值,地址输入),
            外部按钮(外部址,点外部),
            沙箱按钮(规格,点击沙箱),
        )


class 恢复区(section):
    '上次打开的目标。没有就不显示'

    def __init__(自身,规格:浏览器规格,点击恢复:可调用):
        if 规格.恢复题 is None:
            super().__init__({
                'class':'restore',
                'data-dsh-css':样式模块,
                'aria-label':'上次打开',
                'hidden':True,
            })
            return
        super().__init__({
            'class':'restore',
            'data-dsh-css':样式模块,
            'aria-label':'上次打开',
        },
            p({
                'class':'restoreLabel',
                'data-dsh-css':样式模块,
            },text('上次打开')),
            p({
                'class':'restoreTitle',
                'data-dsh-css':样式模块,
            },text(规格.恢复题)),
            p({
                'class':'restoreUrl',
                'data-dsh-css':样式模块,
            },text(规格.恢复址 if 规格.恢复址 is not None else '')),
            按钮(
                '恢复页面',
                变体='primary',
                尺寸='sm',
                按下=点击恢复,
            ),
        )


class 占位(div):
    '没有目标或正在打开时的说明'

    def __init__(自身,规格:浏览器规格):
        super().__init__({
            'class':'placeholder',
            'data-dsh-css':样式模块,
            'hidden':规格.显示占位 is not True,
        },div(
            {'class':'start','data-dsh-css':样式模块},
            text(规格.占位文),
        ))


class 视口(div):
    '呈现按这个 id 找容器。id 跨轮相同，容器随这一轮描述重建'

    def __init__(自身,视口标识:str):
        super().__init__({
            'id':视口标识,
            'class':'viewport',
            'data-dsh-css':样式模块,
            'aria-label':'浏览器',
        })


class 内容区(div):
    '恢复区、占位与视口'

    def __init__(自身,规格:浏览器规格,视口标识:str,点击恢复:可调用):
        super().__init__({
            'class':'content',
            'data-dsh-css':样式模块,
            'aria-busy':'true' if 规格.加载中 else 'false',
        },
            恢复区(规格,点击恢复),
            占位(规格),
            视口(视口标识),
        )
