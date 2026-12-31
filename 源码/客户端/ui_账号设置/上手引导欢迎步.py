'欢迎页。必须明确点下开始按钮'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,em,h1,p,元素
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式
lazy from ..ui_基础界面组件 import 组件
lazy from .上手引导状态 import 引导变了
lazy from .上手引导插图 import 上手引导插图,插图地址工具
lazy from .样式_桌面上手引导 import 样式模块,所有样式 as 桌面样式

__all__=['上手引导欢迎步','欢迎步规格','欢迎步规格工具','所有样式']

所有样式=(*桌面样式,*按钮样式)


@数据类(frozen=True)
class 欢迎步规格:
    '''欢迎页的只读形状。
    busy 缺席按 False；
    onStart 缺席就不响应。
    '''
    是否忙碌:bool=False
    开始:可调用|None=None


class 欢迎步规格工具:
    '欢迎步份额的读取'

    @staticmethod
    def 读欢迎步规格(属性:dict)->欢迎步规格:
        '外部份额只在这里读一次'
        if type(属性) is not dict:
            raise TypeError('上手引导欢迎步份额必须是 dict')
        return 欢迎步规格(
            是否忙碌=bool(属性.get('busy')),
            开始=属性.get('onStart'),
        )


class 上手引导欢迎步(组件):
    '欢迎文字和开始设置'
    __样式表__=所有样式
    __监听事件__=(引导变了,)#父级只换份额，画由这一层自己刷

    def 渲染(自身)->元素:
        '欢迎文字、开始按钮和插图'
        规格=欢迎步规格工具.读欢迎步规格(自身.属性)
        题=h1({'id':'desktop-onboarding-title','tabIndex':-1},
            '欢迎使用 ',
            em({'data-dsh-css':样式模块,'class':'brand'},
                'DeepSeek Harness'),
        )
        文=div({'data-dsh-css':样式模块,'class':'copy'},
            题,
            p({'data-dsh-css':样式模块,'class':'heroDescription'},
                'DeepSeek Harness 会以本地文件夹作为工作区，'
                '通过调用各种工具，读写本机文件，完成搜索整理资料、'
                '制作文档表格、编写代码、排查问题等各种任务。'),
            自身.开始按钮(规格),
        )
        浅,深='onboarding-welcome-zh.webp','onboarding-welcome-zh-dark.webp'
        图=上手引导插图({
            'src':插图地址工具.图地址(浅),
            'darkSrc':插图地址工具.图地址(深),
            'class':'welcomeArtwork',
        })
        图盒=div({'data-dsh-css':样式模块,
            'class':'welcomeIllustration','aria-hidden':'true'},图)
        return div({'data-dsh-css':样式模块,'class':'content welcome'},文,图盒)

    def 点击_开始按钮(自身,_事件:object=None):
        '交给当前的 onStart'
        规格=欢迎步规格工具.读欢迎步规格(自身.属性)
        if 规格.开始 is not None:
            规格.开始()

    def 开始按钮(自身,规格:欢迎步规格)->元素:
        '必须明确点下的开始按钮'
        return 按钮(
            子节点='开始设置',
            变体='primary',
            附加类='action start',
            禁用=规格.是否忙碌,
            按下=自身.点击_开始按钮,
            额外属性={'data-dsh-css':样式模块},
        )
