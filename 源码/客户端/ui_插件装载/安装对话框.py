'安装对话框：规格、检查、安装中、已安装和失败'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,p,span,元素
lazy from ..ui_基础界面组件 import 模态规格,模态样式模块
lazy from ..ui_基础界面组件 import 锚名工具
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import 终端块
lazy from ..ui_基础界面组件 import 组件
lazy from .常量 import 样式模块,所有样式
lazy from .骨架 import 主体行,主体块
lazy from .装载存储 import 变化事件
lazy from .安装结果 import 结果页,终端文案
lazy from .安装规格 import 规格页
if 仅类型检查:
    from .装载存储 import 安装状态

__all__=['安装对话框','安装对话框规格']


@数据类(frozen=True)
class 安装对话框规格:
    '安装对话框这一轮要画的东西。渲染只读这里'
    控制器:object
    关闭:可调用
    编辑规格:可调用
    运行:可调用
    取消:可调用
    核对:可调用
    切换详情:可调用
    启用刚装:可调用
    允许构建:可调用
    切换注册表:可调用
    选择注册表:可调用
    更换注册表:可调用
    使用镜像:可调用

    @classmethod
    def 从份额(类,属性:dict)->安装对话框规格:
        '只收控制器和对照表里的回调。缺了就抛，页面和 window 不进来'
        if type(属性) is not dict:
            raise TypeError('安装对话框份额必须是 dict')
        回调键=(
            'onClose','onEditSpec','onRun','onCancel','onReconcile',
            'onToggleDetails','onEnableNow','onApproveBuilds',
            'onToggleRegistry','onChooseRegistry','onChangeRegistry',
            'onUseGithubMirror',
        )
        if '控制器' not in 属性:
            raise ValueError('安装对话框份额缺少 控制器')
        for 键 in 回调键:
            if 键 not in 属性:
                raise ValueError('安装对话框份额缺少 '+键)
        return 类(
            控制器=属性['控制器'],
            关闭=属性['onClose'],
            编辑规格=属性['onEditSpec'],
            运行=属性['onRun'],
            取消=属性['onCancel'],
            核对=属性['onReconcile'],
            切换详情=属性['onToggleDetails'],
            启用刚装=属性['onEnableNow'],
            允许构建=属性['onApproveBuilds'],
            切换注册表=属性['onToggleRegistry'],
            选择注册表=属性['onChooseRegistry'],
            更换注册表=属性['onChangeRegistry'],
            使用镜像=属性['onUseGithubMirror'],
        )

    def 安装(自身)->安装状态:
        '这一轮的安装状态。控制器就地改这份状态，渲染时现读才对得上'
        return 自身.控制器.读快照().安装


class 对话框页:
    '安装对话框在规格之前的两种整页：镜像恢复与已确认版本'

    @staticmethod
    def 镜像页(自身,安装:安装状态)->dict:
        'GitHub 失败后的镜像或换一种方式'
        另一=安装.已问镜像()

        def 采用(_事件:object=None):
            '已经在问镜像时先打开包名引导'
            if 另一:
                自身.引导开=True
            自身.规格.使用镜像()

        标题='连接 GitHub 超时' if 安装.失败 is not None and 安装.失败.种类=='timeout' else '无法访问 GitHub'
        return {
            'open':安装.打开,'onClose':自身.规格.关闭,
            'title':标题,'closeLabel':'关闭',
            'description':'请尝试其他安装来源。',
            'footer':[
                按钮('取消',变体='outline',按下=自身.规格.关闭),
                按钮('试试其他方式' if 另一 else '改用国内镜像',变体='primary',按下=采用),
            ],
        }

    @staticmethod
    def 已确认页(自身,安装:安装状态)->dict:
        '没有规格表。检查、拒绝后重试，或取消后安装'
        检查中=安装.阶段=='checking'
        问题=安装.输入错误
        确认=安装.已确认
        子=[主体块(主体行(
            规格=安装.规格,标题=确认.标题,版本=确认.版本,显示规格=True,
        ))]
        if 检查中:
            子.append(p({'data-dsh-css':样式模块,'class':'status statusWithDot','role':'status'},
                状态点标记(状态='ongoing'),
                '正在检查…',
            ))
        elif 问题 is not None:
            已解析=None if 安装.注册表组 is None else 安装.注册表组.已解析
            子.append(p({'data-dsh-css':样式模块,'class':'inputError','role':'alert'},问题.句(已解析)))
        体=div({'data-dsh-css':样式模块,'class':'installBody','data-install-phase':安装.阶段},*子)
        脚=None
        if not 检查中:
            脚=[
                按钮('关闭',变体='outline',按下=自身.规格.关闭),
                按钮('安装' if 问题 is None else '重试',变体='primary',按下=自身.规格.运行),
            ]
        return {
            'open':安装.打开,'onClose':自身.规格.关闭,
            'title':'安装插件' if 问题 is None else '无法安装此插件',
            'closeLabel':'关闭','class':'installDialog','children':体,'footer':脚,
        }


class 安装对话框(组件):
    '失败留下的脚本在这里允许'
    __样式表__=所有样式
    __监听事件__=(变化事件,)#安装阶段与运行表随控制器广播换

    def __init__(自身,属性:dict):
        '引导开合与自填地址留在实例上；注册表的锚名一次算定'
        super().__init__(属性)
        自身.规格=安装对话框规格.从份额(自身.属性)
        自身.引导开=False
        自身.自定义草稿=''
        自身.注册表锚名=锚名工具.新锚名('安装源')

    def 组合守卫(自身,事件:object)->bool:
        '合成中的按键与带 229 键码的那一记都不算提交'
        return 事件.isComposing==True or 事件.keyCode==229

    def 子组件(自身)->tuple:
        '安装详情里每一块运行终端。它们各有展开与复制，内容随运行标识换'
        安装=自身.规格.安装()
        if 安装.详情展开 is not True:
            return ()
        声明=[]
        标签文=终端文案.全部(安装.阶段)
        序=0
        for 运行 in 安装.运行表:
            声明.append((运行.槽标识(序),终端块,运行.终端份额(标签文)))
            序=序+1
        return tuple(声明)

    def 渲染(自身)->元素:
        '按阶段选一页，整棵对话框。关着时交一个不占布局的空壳'
        自身.规格=安装对话框规格.从份额(自身.属性)
        安装=自身.规格.安装()
        if 安装.打开 is not True:
            return span({'style':'display:contents'})
        框规格=模态规格.从份额(自身.画页(自身.规格,安装))
        return div({
            'class':'root','data-dsh-css':模态样式模块,
        },*框规格.拼对话框(自身.点击_关闭按钮))

    def 画页(自身,规格:安装对话框规格,安装:安装状态)->dict:
        '按阶段选一页。GitHub 连不上时先给镜像恢复'
        阶段=安装.阶段
        if 安装.镜像恢复注册表() is not None:
            return 对话框页.镜像页(自身,安装)
        if 阶段 in ('idle','checking') and 安装.已确认 is not None:
            return 对话框页.已确认页(自身,安装)
        if 阶段 in ('idle','checking'):
            return 规格页.画(自身,安装,自身.注册表锚名)
        return 结果页.画(规格,安装,自身.取坑)

    def 点击_关闭按钮(自身,_事件:object=None):
        '关掉对话框'
        自身.规格.关闭()
