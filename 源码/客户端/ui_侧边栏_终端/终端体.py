'终端正文：屏幕、状态条与错误条。整棵描述每轮重算'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,p,section,text
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import path,rect
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_侧边栏_右侧 import 页签变了
lazy from .终端视图.模型 import 终端状态变了
lazy from .终端屏幕 import 终端屏幕,所有样式,样式模块

__all__=[
    '终端体','终端体规格','新建终端体','页上实例键',
    '样式模块','所有样式',
]

页上实例键='按页终端体'


################################ 份额 ################################

@数据类(frozen=True)
class 终端体规格:
    '一节终端正文的只读形状。渲染只读这里'
    有状态:bool=False
    缺失:bool=False
    页标识:str=''
    可见:bool=False
    阶段:str=''
    状态文:str|None=None
    结束:bool=False
    可重试:bool=False
    只读:bool=False
    有信息:bool=False
    错误:str|None=None
    打开页签:object=None
    模型:object=None
    原始:object=None


################################ 正文 ################################

class 终端体(组件):
    '终端屏幕、状态条与错误条'
    必需份额=('页签','终端视图')
    __样式表__=所有样式
    __监听事件__=(页签变了,终端状态变了)#页签与终端状态变了就重算

    def __init__(自身,属性:dict):
        '屏幕与模型挂载留到首次渲染'
        super().__init__(属性)
        自身.屏幕=None
        自身.模型=None
        自身.挂载拆=None
        自身.规格=None
        自身.规格源=None

    def 取规格(自身)->终端体规格:
        '份额整份换过才重读'
        if 自身.规格源 is 自身.属性:
            return 自身.规格
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('终端体份额必须是 dict')
        for 名 in ('页签','终端视图'):
            if 名 not in 属性 or 属性[名] is None:
                raise ValueError('终端体缺少 '+名)
        签=属性['页签'].读()['tab']
        标识=str(签['id'])
        模型=属性['终端视图'](标识)
        状态=模型.读状态()
        if 状态 is None:
            自身.规格=终端体规格(
                有状态=False,
                页标识=标识,
                可见=签['visible'] == True,
                打开页签=签['actions']['openTab'],
                模型=模型,
            )
            自身.规格源=自身.属性
            return 自身.规格
        if 状态.get('issue')=='missingTerminal':
            自身.规格=终端体规格(
                有状态=True,
                缺失=True,
                页标识=标识,
                可见=签['visible'] == True,
                打开页签=签['actions']['openTab'],
                模型=模型,
                原始=状态,
            )
            自身.规格源=自身.属性
            return 自身.规格
        阶段=状态['phase']
        信息=状态.get('info')
        状态文=None
        if 阶段=='idle' or 阶段=='loading':
            状态文='正在读取终端环境…'
        elif 阶段=='creating':
            状态文='正在启动…'
        elif 阶段=='connecting':
            状态文='正在连接…'
        elif 阶段=='disconnected':
            状态文='连接已断开。'
        elif 信息 is not None and 信息['state']=='exited':
            退出码=信息.get('exitCode')
            if 退出码 is None:
                退出码='—'
            状态文='进程已退出（'+str(退出码)+'）'
        elif 信息 is not None and 信息['state']=='failed':
            状态文='不可用'
        elif 阶段=='closed':
            状态文='终端已关闭。'
        结束=阶段=='closed' or (信息 is not None and 信息['state']=='exited')
        可重试=(not 结束) and (阶段=='failed' or 阶段=='disconnected')
        运行中=False
        if 信息 is not None and 阶段=='connected' and 信息['state']=='running':
            运行中=True
        只读=运行中 and not 状态['writable']
        错误=None
        if 阶段!='disconnected':
            问题=状态.get('issue')
            if 问题 is not None:
                if 问题=='recoveryFailed':
                    错误='恢复终端失败。'
                elif 问题=='inputFull':
                    错误='输入缓冲区已满，请重新连接后重试。'
                elif 问题=='cleanupFailed':
                    错误='终端未能结束。'
                elif 问题=='missingTerminal':
                    错误='此终端已不存在，请新建终端。'
                elif 问题=='attachmentEnded':
                    错误='终端连接已结束，请重新连接。'
                elif 问题=='invalidOutput':
                    错误='终端画面传输异常，请重新连接。'
                elif 问题=='terminalLimit':
                    错误='终端数量已达上限，请关闭不用的终端后重试。已退出的终端也计入数量。'
                else:
                    错误=问题
            elif 状态.get('error') is not None:
                错误=状态['error']
            elif 信息 is not None and 信息.get('error') is not None:
                错误=信息['error']
        自身.规格=终端体规格(
            有状态=True,
            缺失=False,
            页标识=标识,
            可见=签['visible'] == True,
            阶段=阶段,
            状态文=状态文,
            结束=结束,
            可重试=可重试,
            只读=只读,
            有信息=信息 is not None,
            错误=None if 错误 is None else str(错误),
            打开页签=签['actions']['openTab'],
            模型=模型,
            原始=状态,
        )
        自身.规格源=自身.属性
        return 自身.规格

    def 换模型(自身,模型:object):
        '同一个模型只挂一次。换模型才退旧挂新'
        if 自身.模型 is 模型:
            return
        if 自身.挂载拆 is not None:
            自身.挂载拆()
            自身.挂载拆=None
        自身.模型=模型
        if 模型 is not None:
            自身.挂载拆=模型.挂载()

    def 接上屏幕(自身):
        '屏幕只建一次'
        if 自身.屏幕 is None:
            自身.屏幕=终端屏幕()

    def 计算新建按钮(自身,尺寸:str)->object:
        '带加号的新建终端按钮'
        图=svg({
            'width':'16',
            'height':'16',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'strokeWidth':'1',
            'aria-hidden':'true',
        },
            path({'d':'M8 2V14','stroke':'currentColor'}),
            path({'d':'M2 8H14','stroke':'currentColor'}),
        )
        标=span({
            'class':'actionIcon',
            'aria-hidden':'true',
            'data-dsh-css':样式模块,
        },图)
        return 按钮(
            [标,'新建终端'],
            变体='primary',
            尺寸=尺寸,
            按下=自身.打开新终端,
        )

    def 计算描边按钮(自身,按钮文字:str,点下:可调用)->object:
        '状态条上的小按钮'
        return 按钮(
            按钮文字,
            变体='outline',
            尺寸='sm',
            按下=点下,
        )

    def 计算缺失块(自身)->object:
        '终端已经不在宿主上，只留新建'
        图形=svg({
            'width':'36',
            'height':'36',
            'viewBox':'0 0 28 28',
            'fill':'none',
            'aria-hidden':'true',
        },
            rect({
                'x':'3','y':'5','width':'22','height':'19','rx':'3',
                'fill':'#17191d',
            }),
            path({
                'd':'m8 10 4 4-4 4M15 18h5',
                'stroke':'#fff',
                'strokeWidth':'1.7',
                'strokeLinecap':'round',
                'strokeLinejoin':'round',
            }),
        )
        return div(
            {'class':'empty','data-dsh-css':样式模块},
            图形,
            p({
                'class':'emptyMessage',
                'role':'alert',
                'data-dsh-css':样式模块,
            },text('此终端已不存在，请新建终端。')),
            自身.计算新建按钮('md'),
        )

    def 计算状态条(自身,规格:终端体规格)->object|None:
        '状态句、只读接管、重试与结束后的新建'
        条子=[]
        if 规格.状态文 is not None:
            条子.append(text(规格.状态文))
        if 规格.只读:
            条子.append(text('此页面当前只读。'))
            条子.append(自身.计算描边按钮('接管输入',自身.接管输入))
        if 规格.可重试:
            if 规格.有信息 is not True:
                if 规格.阶段=='disconnected':
                    按钮文字='重新连接'
                else:
                    按钮文字='重试'
                条子.append(自身.计算描边按钮(按钮文字,自身.重新读取))
            else:
                条子.append(自身.计算描边按钮('重新连接',自身.重新连接))
        if 规格.结束:
            条子.append(自身.计算新建按钮('sm'))
        if len(条子)==0:
            return None
        return div({
            'class':'status',
            'data-dsh-css':样式模块,
            'role':'status',
        },*条子)

    def 计算错误条(自身,规格:终端体规格)->object|None:
        '模型报出的错误单独一行'
        if 规格.错误 is None:
            return None
        return p({
            'class':'error',
            'data-dsh-css':样式模块,
            'role':'alert',
        },text('终端错误：'+规格.错误))

    def 计算屏幕(自身,规格:终端体规格)->object|None:
        '有进程信息才画屏幕。这一轮先吃帧再出描述'
        if 规格.有信息 is not True:
            return None
        自身.接上屏幕()
        自身.屏幕.同步(规格.原始,规格.模型)
        return 自身.屏幕.计算描述(规格.原始,规格.可见,'终端')

    def 渲染(自身)->object:
        '三块固定槽。屏幕、状态条与错误条都在这一轮重算'
        规格=自身.取规格()
        自身.换模型(规格.模型)
        if 规格.缺失:
            屏幕=自身.计算缺失块()
            return section({
                'class':'root',
                'data-sidebar-terminal':'',
                'data-dsh-css':样式模块,
            },屏幕)
        屏幕=自身.计算屏幕(规格)
        状态条=自身.计算状态条(规格)
        错误条=自身.计算错误条(规格)
        子=[]
        if 状态条 is not None:
            子.append(状态条)
        if 屏幕 is not None:
            子.append(屏幕)
        if 错误条 is not None:
            子.append(错误条)
        return section({
            'class':'root',
            'data-sidebar-terminal':'',
            'data-dsh-css':样式模块,
        },*子)

    def 打开新终端(自身):
        '用新终端替换当前页签'
        自身.取规格().打开页签('terminal',{'replaceTab':True})

    def 接管输入(自身):
        '向模型要回这一路的输入'
        模型=自身.取规格().模型
        if 模型 is not None:
            模型.接管输入()

    def 重新读取(自身):
        '再向宿主读一次这路终端'
        模型=自身.取规格().模型
        if 模型 is not None:
            模型.刷新()

    def 重新连接(自身):
        '进程还在时重新附着以拿回输入'
        模型=自身.取规格().模型
        if 模型 is not None:
            模型.接管输入()

    def 拆除(自身):
        '卸挂模型与屏幕，再走外壳'
        if 自身.挂载拆 is not None:
            自身.挂载拆()
            自身.挂载拆=None
        if 自身.屏幕 is not None:
            自身.屏幕.卸下()
            自身.屏幕=None
        自身.模型=None
        super().拆除()


def 新建终端体(属性:dict)->终端体:
    '调用点入口：只按属性交回组件实例'
    if type(属性) is not dict:
        raise TypeError('终端体份额必须是 dict')
    if '页面' not in 属性 or 属性['页面'] is None:
        raise ValueError('终端体份额缺少 页面')
    return 终端体(属性)
