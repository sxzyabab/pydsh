from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 侧边栏浏览器错误
lazy from ..ui_侧边栏_右侧 import 席名右侧签正文,席名右侧签标题
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import path
lazy from .定义 import 浏览器种类,浏览器标识,导航变了,控件变了
lazy from .视图.内嵌帧呈现形式 import 内嵌帧呈现形式
lazy from .浏览器.内嵌帧实现 import 内嵌帧实现
lazy from .视图.浏览器体组件 import 浏览器体
lazy from .视图.浏览器标题 import 浏览器标题
lazy from .浏览器.控制 import 浏览器控制器
lazy from .electron.electron网页视图实现 import electron网页视图实现
lazy from .electron.electron网页视图呈现形式 import electron网页视图呈现形式
lazy from . import (
    定义,
    页表,
    浏览器,
    视图,
    electron,
    异常,
    类型,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=[
    '定义','页表','浏览器','视图','electron',
    '异常','类型',
    '侧边栏浏览器界面插件',
]


class 侧边栏浏览器界面插件:
    '登记浏览器类型、快捷键、正文和标题'
    依赖=['slots','sidebarRight','sidebarRightTabs']

    def __init__(自身,上下文:上下文,配置值:object|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        桌面=None
        桥错误=[None]
        def 接上页面(页面:页面|None):
            '类型和帧先登记。桌面桥读失败只记下，正文区再显示'
            nonlocal 桌面
            if 页面 is None:
                raise 侧边栏浏览器错误('调用方没有传入页面')
            try:
                载体=getattr(页面.窗口,'dshDesktop',None)
                #缺属性是 undefined，不是 None。undefined 为假，再读属性会抛
                if 载体 and getattr(载体,'protocolVersion',None)==1:
                    浏览器=getattr(载体,'browser',None)
                    if 浏览器:
                        桌面=浏览器
            except Exception as 错误:
                桥错误[0]=str(错误)
        from ..ui_渲染器 import 挂载工具
        挂载工具.挂接上页面(上下文,接上页面,'ui-sidebar-browser: 页面钩子')

        def 装快捷键(快捷上下文:上下文)->object:
            'shortcuts 就绪后登记新浏览器页命令'
            def 登记()->object:
                '命令名用中文表原文'
                def 标签()->str:
                    '命令名称'
                    return '浏览器'

                def 解析(面:object)->dict:
                    '没有当前会话就挡住，否则从目标打开浏览器页'
                    if isinstance(面,dict):
                        元素=面.get('target')
                    else:
                        元素=面.target
                    目标=上下文.sidebarRight.命令目标(元素)
                    if 目标 is None:
                        return {'status':'blocked','reason':'请先打开一个会话'}

                    def 跑():
                        '从当前目标打开浏览器页'
                        上下文.sidebarRight.从目标打开标签('browser',目标)

                    return {'status':'handled','run':跑}

                return 快捷上下文.shortcuts.register({
                    'id':'browser.new',
                    'label':标签,
                    'aliases':['browser','new browser tab'],
                    'defaults':{
                        'desktop:macos':{'code':'KeyT','modifiers':['primary']},
                        'desktop:windows':{'code':'KeyT','modifiers':['primary']},
                        'desktop:linux':{'code':'KeyT','modifiers':['primary']},
                        'web:macos':{'code':'KeyT','modifiers':['primary','alt']},
                        'web:windows':{'code':'KeyT','modifiers':['primary','alt']},
                    },
                    'regions':['page','editable','terminal'],
                    'modals':[],
                    'resolve':解析,
                })

            return 快捷上下文.副作用(登记,'ui-sidebar-browser: shortcut')

        上下文.inject(['shortcuts'],装快捷键)

        class 浏览器存储:
            '这一会话的标签导航记录。写入用方法，变化用 context 广播'
            def __init__(自身,范围:上下文):
                自身.范围=范围
                自身.快照={'byTab':{}}

            def 读快照(自身)->dict:
                '当前状态。两次变化之间是同一个对象'
                return 自身.快照

            def 订(自身,监听:可调用)->object:
                '导航记录变了就通知。广播不带载荷，监听直接收'
                return 自身.范围.监听(导航变了,监听)

            def 替换(自身,标签标识:str,状态:dict):
                '写入这一标签的导航记录'
                自身.快照['byTab'][标签标识]=状态
                自身.范围.广播(导航变了)

            def 遗忘(自身,标签标识:str):
                '丢掉这一标签，其它标签留下'
                自身.快照['byTab'].pop(标签标识,None)
                自身.范围.广播(导航变了)

        def 登记类型()->object:
            '登记 browser 类型。桌面宾客在隐藏时仍保留挂载'
            def 类型名()->str:
                '标签类型名'
                return '浏览器'

            def 向导名()->str:
                '向导标题'
                return '浏览器'

            def 向导说明()->str:
                '向导说明'
                return '浏览网页'

            蓝='#539CFA'
            def 浏览器向导图(尺寸:int=36,类名:str|None=None)->object:
                '固定配色的浏览器向导图。向导按尺寸、类名调用'
                属性={
                    'width':str(尺寸),
                    'height':str(尺寸),
                    'viewBox':'0 0 36 36',
                    'fill':'none',
                    'xmlns':'http://www.w3.org/2000/svg',
                    'aria-hidden':'true',
                }
                if isinstance(类名,str) and 类名!='':
                    属性['class']=类名
                return svg(属性,
                    path({'d':'M17.9995 28.1465C23.6034 28.1465 28.1461 23.6038 28.1461 18C28.1461 12.3963 23.6034 7.85352 17.9995 7.85352C12.3958 7.85352 7.85303 12.3963 7.85303 18C7.85303 23.6038 12.3958 28.1465 17.9995 28.1465Z','stroke':蓝,'strokeWidth':'2'}),
                    path({'d':'M8.57764 18H27.4211','stroke':蓝,'strokeWidth':'2','strokeLinecap':'square'}),
                    path({'d':'M17.999 28.1467C20.0576 28.1467 21.6228 23.6039 21.6228 18C21.6228 12.3963 20.0576 7.85352 17.999 7.85352','stroke':蓝,'strokeWidth':'2'}),
                    path({'d':'M17.9992 28.1467C15.9407 28.1467 14.3755 23.6039 14.3755 18C14.3755 12.3963 15.9407 7.85352 17.9992 7.85352','stroke':蓝,'strokeWidth':'2'}),
                )
            return 上下文.sidebarRightTabs.登记(
                浏览器标识,
                浏览器种类,
                类型名,
                多开=True,
                保留挂载=桌面 is not None,
                向导表=(
                    {
                        'id':'new',
                        'commandId':'browser.new',
                        'order':30,
                        'title':向导名,
                        'description':向导说明,
                        'icon':浏览器向导图,
                    },
                ),
            )

        def 装帧(范围:上下文,按会话取页:可调用):
            '按会话持有页表，并把正文登记进右侧签'
            会话表={}
            存储表={}

            def 寿命()->可调用:
                '卸插件时拆掉这一作用域里的页'
                def 拆帧():
                    '拆掉已建的页'
                    待办=list(会话表.values())
                    会话表.clear()
                    for 面 in 待办:
                        面['dispose']()

                return 拆帧

            范围.副作用(寿命,'ui-sidebar-browser.frames')

            def 挂正文()->object:
                '正文进带键席'
                def 登记()->object:
                    '登记 browser 正文'
                    def 注入(会话标识:str,动作:object,*位置参数:object)->dict:
                        '同一会话复用页表，只重绑会话存储'
                        存储=存储表.get(会话标识)
                        if 存储 is None:
                            存储=浏览器存储(范围)
                            存储表[会话标识]=存储
                        已有=会话表.get(会话标识)
                        if 已有 is not None:
                            已有['rebind'](存储)
                            return 已有
                        新建页=按会话取页(会话标识)
                        页表={}
                        当前存储={'值':存储}

                        def 取控制器(标识:str)->浏览器控制器|None:
                            '按标签取出控制器'
                            持有=页表.get(标识)
                            if 持有 is None:
                                return None
                            return 持有['controller']

                        def 读浏览器状态(键:str)->dict|None:
                            '这一签的控制器快照。没有这一签就 None'
                            持有=页表.get(键)
                            if 持有 is None:
                                return None
                            return 持有['controller'].读快照()

                        def 挂载(请求:dict)->可调用:
                            '提交容器后建或复用控制器，并订上界面刷新'
                            标签标识=请求['tabId']
                            出现标识=请求['出现标识']
                            持有=页表.get(标签标识)
                            if 持有 is None or 持有['出现标识'] is not 出现标识:
                                if 持有 is not None:
                                    持有['controller'].拆除()
                                控制器=浏览器控制器({
                                    'tabId':标签标识,
                                    'applicationOrigin':请求['applicationOrigin'],
                                    'initial':请求.get('initial'),
                                    '存储':当前存储['值'],
                                    '上下文':范围,
                                    'createPage':新建页,
                                    'openTab':请求['openTab'],
                                })
                                持有={'出现标识':出现标识,'controller':控制器}
                                页表[标签标识]=持有
                            隐藏=持有['controller'].挂载(请求['viewportId'],请求['window'],请求['页面'])
                            持有['controller'].开始(请求.get('initialUrl'))
                            变更=请求.get('onChange')
                            退订=None
                            if callable(变更):
                                def 接变更(*_忽略:object):
                                    '控制器广播不带载荷，转成无参回调'
                                    变更()
                                退订=范围.监听(控件变了,接变更)

                            def 收起():
                                '结束这次物理附着，不关掉标签'
                                if callable(退订):
                                    退订()
                                隐藏()

                            return 收起

                        def 拆除():
                            '拆掉这一会话里的全部页'
                            待办=list(页表.values())
                            页表.clear()
                            for 持有 in 待办:
                                持有['controller'].拆除()

                        def 重绑(新存储:object):
                            '之后的检查点写到新的会话绑定'
                            当前存储['值']=新存储
                            for 持有 in 页表.values():
                                持有['controller'].重绑(新存储)

                        def 加载地址(标识:str,值:str):
                            '校验并加载这一签的地址'
                            控制器=取控制器(标识)
                            if 控制器 is not None:
                                控制器.加载地址(值)

                        def 恢复(标识:str):
                            '恢复这一签保存的地址'
                            控制器=取控制器(标识)
                            if 控制器 is not None:
                                控制器.恢复()

                        def 后退(标识:str):
                            '这一签后退'
                            控制器=取控制器(标识)
                            if 控制器 is not None:
                                控制器.后退()

                        def 前进(标识:str):
                            '这一签前进'
                            控制器=取控制器(标识)
                            if 控制器 is not None:
                                控制器.前进()

                        def 刷新(标识:str):
                            '恢复保存的地址，或重载已经打开的页'
                            控制器=取控制器(标识)
                            if 控制器 is not None:
                                控制器.刷新()

                        def 设沙箱(标识:str,启用:bool):
                            '应用这一签的嵌入沙箱开关'
                            控制器=取控制器(标识)
                            if 控制器 is not None:
                                控制器.设沙箱(启用)

                        def 读桥错误()->str|None:
                            '桌面桥没读成时的说明。没有就是 None'
                            return 桥错误[0]

                        面={
                            'bridgeError':读桥错误,
                            '浏览器存储':存储,
                            '浏览器状态':读浏览器状态,
                            'mount':挂载,
                            'dispose':拆除,
                            'rebind':重绑,
                            'loadUrl':加载地址,
                            'restore':恢复,
                            'goBack':后退,
                            'goForward':前进,
                            'reload':刷新,
                            'setSandbox':设沙箱,
                        }
                        会话表[会话标识]=面
                        return 面

                    return 范围.slots.register({
                        'name':席名右侧签正文,
                        'key':浏览器标识,
                        'inject':注入,
                    },浏览器体)

                return 范围.slots.inject(席名右侧签正文,登记)

            范围.副作用(挂正文,'ui-sidebar-browser.body')

        def 按壳装帧():
            if 桌面 is None:
                def 取内嵌页(会话标识:str)->可调用:
                    '网页壳不按会话分提供方'
                    def 创建内嵌帧页(选项:dict)->dict:
                        '组装空闲的内嵌帧提供方和它的文档呈现'
                        帧盒=[None]

                        def 已加载(修订:object):
                            '这一代文档加载完'
                            帧盒[0].处理已加载(修订)

                        def 失败(修订:object):
                            '这一代文档加载失败'
                            帧盒[0].处理加载失败(修订)

                        def 重挂():
                            '容器重新挂上后重载'
                            帧盒[0].刷新()

                        呈现=内嵌帧呈现形式({'loaded':已加载,'failed':失败,'remounted':重挂})
                        帧=内嵌帧实现(选项,呈现)
                        帧盒[0]=帧
                        return {'frame':帧,'presentation':呈现}
                    return 创建内嵌帧页

                装帧(上下文,取内嵌页)
            else:
                def 等桌面(范围:上下文):
                    '工作区服务就绪后，用 Electron 宾客装页'
                    注册表=范围.workspaceRegistry

                    def 取电子页(会话标识:str)->可调用:
                        '这一会话的页工厂。存储账户按工作区归属定'
                        def 工作区账户(信号:object)->str:
                            '用规范工作目录做存储账户'
                            工作区=None
                            for 项 in 注册表.列出():
                                for 标识 in 项.会话标识列:
                                    if 标识==会话标识:
                                        工作区=项
                                        break
                                if 工作区 is not None:
                                    break
                            if 工作区 is None:
                                return 'session:'+str(会话标识)
                            return 'cwd:'+str(工作区.路径)

                        def 新建页(选项:dict)->dict:
                            '组装空闲的 Electron 页。宾客等到挂载和导航再创建'
                            帧盒=[None]

                            def 已挂():
                                '容器挂上后附着宾客'
                                帧盒[0].挂上()

                            def 已卸():
                                '容器拿走前脱离宾客'
                                帧盒[0].脱离()

                            呈现=electron网页视图呈现形式({'mounted':已挂,'unmounted':已卸})
                            帧=electron网页视图实现(选项,桌面,工作区账户,呈现,范围)
                            帧盒[0]=帧
                            return {'frame':帧,'presentation':呈现}

                        return 新建页

                    装帧(范围,取电子页)

                上下文.inject(['workspaceRegistry'],等桌面)

        def 挂标题()->object:
            '标签页标题进带键席'
            def 登记标题()->object:
                '登记 browser 标题'
                return 上下文.slots.register({
                    'name':席名右侧签标题,
                    'key':浏览器标识,
                },浏览器标题)

            return 上下文.slots.inject(席名右侧签标题,登记标题)

        上下文.副作用(挂标题,'ui-sidebar-browser.title')
        上下文.副作用(登记类型,'ui-sidebar-browser.type')
        按壳装帧()

default=侧边栏浏览器界面插件
