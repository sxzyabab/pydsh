'窗口级键盘序列的宿主配置注入'
from __future__ import annotations
lazy import os,sys
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.异常 import 桥接服务异常
lazy from ...依赖.cordis import 服务
lazy from .异常 import 快捷键错误,抛出桌面键盘桥不可用
lazy from .协议 import (
    绑定问题,
    初始快捷键配置,
    规范化绑定,
    绑定重叠,
    呈现绑定,
)
lazy from .配置 import 快捷键配置
lazy from . import (
    异常,
    原生,
    持久化,
    绑定,
    配置文档,
    协议,
    类型,
    注册表,
    存储,
    dom,
)
lazy from .注册表 import 快捷键注册表
lazy from .dom import 探测环境,安装键盘
lazy from .存储 import Web快捷键存储,桌面快捷键存储
lazy from .原生 import 安装原生键盘
lazy from ..ui_入口 import 发起页,页面拆除时执行,页面装备时执行
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=[
    '快捷键入口插件',
    '异常','原生','持久化','绑定','配置文档','协议',
    '快捷键服务','类型','注册表','存储','dom',
]

class 快捷键服务(服务):
    'Cordis 键盘提供方。每页一份适配器与键盘，目录与配置全进程共享'
    依赖=[]
    def __init__(自身,上下文:上下文):
        '建共享注册表。页面逐个由 接上页面 交进来'
        if os.name=='nt':#本机系统，等页面再按文档标记改
            平台='windows'
        elif sys.platform=='darwin':
            平台='macos'
        else:
            平台='linux'
        super().__init__(上下文,'shortcuts')
        自身.runtime='web'#壳，第一页到达时定性
        自身.platform=平台
        自身.已定环境=False#部署环境只定性一次
        自身.页面表={}
        自身.stopSequenceMs=快捷键配置().停止序列毫秒#页面不携带宿主注入，用默认间隔
        自身.注册表=快捷键注册表(上下文,自身.runtime,自身.platform,初始快捷键配置())#先是 loading
        自身.固定监听=set()
        自身.活跃=True
        自身.已连接=False

        def 发布(快照:dict):
            '适配器推送已接受快照'
            if 自身.活跃 and 自身.已连接 and 快照['sequence']>=自身.读配置()['sequence']:
                自身.注册表.configure(快照)

        自身.发布=发布#页面后补存储时还要用同一份

        #页面到达时装上这一页的键盘，离开时只卸这一页
        def 页面走了(页面:页面):
            '这一页拆了：卸掉它自己的键盘、存储监听与桌面订阅'
            项=自身.页面表.pop(id(页面),None)
            if 项 is None:
                return
            for 卸 in 项['卸载']:
                try:
                    卸()
                except 桥接服务异常:
                    pass#连接已断，监听随连接消失

        def 订离开()->可调用:
            '页面注销时清理'
            return 页面拆除时执行(页面走了)
        上下文.副作用(订离开,'shortcuts: page lifetimes')

        def 订到达()->可调用:
            '页面装备时接上这一页的键盘。插件卸载时退订'
            return 页面装备时执行(自身.接上页面)
        上下文.副作用(订到达,'shortcuts: page hook')
        自身.同步定义()

    def 接上页面(自身,页面:页面|None):
        '每一页到达时补上它自己的环境、存储和键盘。重复调用是空操作'
        if 页面 is None:
            raise 快捷键错误('接上页面没有页面')
        键=id(页面)
        if 键 in 自身.页面表:
            return
        窗口=页面.窗口
        环境=探测环境(窗口.document,窗口.navigator)
        if 自身.已定环境 is False:
            自身.runtime=环境['runtime']
            自身.platform=环境['platform']
            自身.注册表.runtime=自身.runtime
            自身.注册表.platform=自身.platform
            自身.已定环境=True
        项={'页面':页面,'键盘':None,'适配器':None,'卸载':[]}
        自身.页面表[键]=项
        try:
            用原生=False
            if 自身.runtime=='desktop':
                桌面=getattr(窗口,'dshDesktop',None)#桥值可能是 undefined
                if 桌面 == None:
                    抛出桌面键盘桥不可用()
                桥键=getattr(桌面,'keyboard',None)
                if 桥键 == None:
                    抛出桌面键盘桥不可用()
                项['键盘']=桥键
                用原生=自身.platform=='macos' or 自身.platform=='windows'
            if 自身.runtime=='web':
                网页=Web快捷键存储(窗口,自身.platform,自身.发布)
                项['适配器']=网页
                项['卸载'].append(网页.dispose)
            else:
                项['适配器']=桌面快捷键存储(窗口)
            def 固定输入(输入:dict):
                'DOM 固定序列'
                自身.投递固定(输入)
            项['卸载'].append(安装键盘(窗口,自身.注册表,固定输入,用原生))
            if 项['键盘'] is not None:
                def 取快照()->dict:
                    '当前已接受配置'
                    return 自身.读配置()
                def 重置固定():
                    '原生输入绕过 DOM 时清掉固定序列'
                    自身.投递固定({'type':'reset'})
                项['卸载'].append(安装原生键盘(窗口,项['键盘'],自身.注册表,取快照,重置固定))
        except Exception:
            #这一页没装好：卸掉已装的部分再抛
            自身.页面表.pop(键,None)
            for 卸 in 项['卸载']:
                try:
                    卸()
                except Exception:
                    pass#清理失败不掩盖原始装配错误
            raise
        自身.同步定义()

    def 选适配器(自身)->object|None:
        '这一条调用发起的页的适配器。没有发起页就不选，绝不借别的页'
        页面=发起页()
        if 页面 is None:
            return None
        项=自身.页面表.get(id(页面))
        if 项 is None:
            return None
        return 项['适配器']

    def 选键盘(自身)->object|None:
        '这一条调用发起的页的桌面键盘。没有发起页就不选'
        页面=发起页()
        if 页面 is None:
            return None
        项=自身.页面表.get(id(页面))
        if 项 is None:
            return None
        return 项['键盘']

    def 读目录(自身)->list:
        '当前可编辑目录行'
        return 自身.注册表.读目录()

    def 读配置(自身)->dict:
        '当前已接受配置'
        return 自身.注册表.读配置()

    def 读固定目录(自身)->list:
        '当前固定目录行'
        return 自身.注册表.读固定目录()

    def 订状态(自身,监听:可调用)->可调用:
        '目录与已接受配置一起变。注册表重算完广播一次 shortcuts/changed'
        return 自身.注册表.订状态(监听)

    def register(自身,命令:dict)->可调用:
        '注册可编辑命令'
        卸=自身.注册表.register(命令)
        自身.同步定义()

        def 拆除():
            '拆除并再同步'
            卸()
            自身.同步定义()

        return 拆除

    def registerFixed(自身,命令:dict)->可调用:
        '注册固定命令'
        卸=自身.注册表.registerFixed(命令)
        自身.同步定义()

        def 拆除():
            '拆除并再同步'
            卸()
            自身.同步定义()

        return 拆除

    def observeFixedInput(自身,监听:可调用)->可调用:
        '观察固定序列输入'
        自身.固定监听.add(监听)

        def 拆除():
            '退订'
            自身.固定监听.discard(监听)

        return 拆除

    def 投递固定(自身,输入:dict):
        '扇出固定输入。先登记的先看到，已消费的键不再触发后面的动作'
        已消费=False
        for 监听 in list(自身.固定监听):#复制后派发
            if 监听 not in 自身.固定监听:#中途退订
                continue
            try:
                if 输入['type']=='reset':
                    监听(输入)
                else:

                    def 消费(原消费:可调用=输入['consume']):
                        '记消费并调用原来的阻止默认'
                        nonlocal 已消费
                        已消费=True
                        原消费()

                    手势={**输入['gesture'],'defaultPrevented':输入['gesture']['defaultPrevented'] or 已消费}
                    监听({'type':'keydown','gesture':手势,'context':输入['context'],'consume':消费})
            except Exception as 错误:
                自身.ctx.日志.错误('固定快捷键处理失败',错误)

    def describeBinding(自身,绑定:dict|None)->dict:
        '按设备物理键和预留规则描述候选'
        规范=None if 绑定 is None else 规范化绑定(绑定,自身.platform)
        冲突=[]
        if 规范 is not None:
            for 行 in 自身.读目录():
                if 行['binding'] is not None and 绑定重叠(行['binding'],规范):
                    冲突.append(行['id'])
            for 行 in 自身.读固定目录():
                for 项 in 行['bindings']:
                    if 绑定重叠(项,规范):
                        冲突.append(行['id'])
                        break#这一行只记一次
        return {
            'binding':规范,
            'keys':呈现绑定(规范,自身.platform)['keys'],
            'issue':None if 规范 is None else 绑定问题(规范,自身.runtime,自身.platform),
            'conflicts':冲突,
        }

    def 同步定义(自身):
        '把当前目录交给每一页的适配器'
        if not 自身.活跃:
            return
        成功=False
        失败=False
        for 项 in list(自身.页面表.values()):
            适配器=项['适配器']
            if 适配器 is None:
                continue
            try:
                快照=适配器.get(自身.注册表.definitions())
                成功=True
                if 自身.活跃 and 快照['sequence']>=自身.读配置()['sequence']:
                    自身.注册表.configure(快照)
            except Exception:
                失败=True
        if 成功:
            自身.已连接=True
        if 失败 or (not 成功 and len(自身.页面表)==0):
            自身.读失败()

    def 读失败(自身):
        '标记不可读'
        if 自身.活跃:
            自身.注册表.configure({**自身.读配置(),'status':'unreadable','error':'read'})

    def edit(自身,编辑:dict,修订:str)->dict:
        '持久化一次已核对操作。失败保留已接受绑定'
        适配器=自身.选适配器()
        if 适配器 is None:
            return {'status':'unreadable','snapshot':自身.读配置()}
        try:
            结果=适配器.edit(编辑,修订)
        except Exception as 错误:
            if 自身.活跃:
                自身.ctx.日志.错误('快捷键偏好保存失败',错误)
            return {'status':'write-failed','snapshot':自身.读配置()}
        if 自身.活跃 and 结果['snapshot']['sequence']>=自身.读配置()['sequence']:
            自身.注册表.configure(结果['snapshot'])
        return 结果

    def recording(自身,活跃:bool):
        '录制层占用键盘时抑制原生菜单加速器'
        适配器=自身.选适配器()
        if 适配器 is None:
            raise 快捷键错误('桌面快捷键桥不可用')
        适配器.recording(活跃)

    def closeWindow(自身):
        '用当前已接受的快捷键 revision 请求关闭 Desktop 窗口'
        键盘=自身.选键盘()
        if 键盘 is None:
            抛出桌面键盘桥不可用()
        键盘.closeWindow(自身.读配置()['revision'])

    
class 快捷键入口插件:
    '起快捷键服务。键盘时序由服务自己读配置，不往旧页面注入脚本'
    依赖=[]
    Config=快捷键配置

    def __init__(自身,上下文:上下文,配置值:快捷键配置):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '服务自己读时序配置，插件体不再做别的'
        快捷键服务(自身.上下文)

default=快捷键入口插件
