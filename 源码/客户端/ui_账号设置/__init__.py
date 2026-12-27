from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from pydantic import BaseModel,ConfigDict,Field
from ...配置.配置 import 页面策略
from . import (
    异常,
    联系配置,
    覆盖层惰性,
    平台页,
    上手引导凭据,
    上手引导设置,
    格式化余额,
    上手引导余额,
    赠金须知,
    账号头像装载,
    浏览器登录,
    授权网址,
    上手引导状态,
    登出图标,
    登录对话框,
    登出对话框,
    账号头像,
    账号平台宿主,
    账号引导,
    账号分区,
    账号须知,
    账号菜单动作,
    账号菜单,
    账号配额须知,
    上手引导插图,
    上手引导欢迎步,
    上手引导额度步,
    上手引导目的步,
    上手引导过程步,
    上手引导确认,
    上手引导表面,
    平台覆盖层,
    桌面上手引导流程,
    桌面上手引导,
    桌面上手引导入口,
    登记界面,
    登记环境,
    静态资产,
    样式_账号头像,
    样式_登录对话框,
    样式_账号须知,
    样式_账号菜单,
    样式_账号分区,
    样式_上手引导表面,
    样式_平台覆盖层,
    样式_桌面上手引导,
)
from .登记界面 import 登记界面
from .联系配置 import 联系配置 as 联系配置模型
from .上手引导设置 import 上手引导进度
from .异常 import 账号设置错误
from ..ui_入口 import 页面装备时执行
from ..ui_入口 import 客户端版本
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=[
    '账号设置界面插件','配置','账号设置配置','异常','联系配置','覆盖层惰性','平台页','上手引导凭据',
    '上手引导设置','格式化余额','上手引导余额','赠金须知','账号头像装载',
    '浏览器登录','授权网址','上手引导状态','登出图标','登录对话框','登出对话框',
    '账号头像','账号平台宿主','账号引导','账号分区','账号须知','账号菜单动作',
    '账号菜单','账号配额须知','上手引导插图','上手引导欢迎步','上手引导额度步',
    '上手引导目的步','上手引导过程步','上手引导确认','上手引导表面','平台覆盖层',
    '桌面上手引导流程','桌面上手引导','桌面上手引导入口','登记环境',
    '登记界面',
]

def 配置(原始:object=None)->dict:
    '合并问卷选项和设备本地的上手引导进度，交出浏览器侧认的字典'
    结果=联系字段({} if 原始 is None else 原始)
    结果.update(引导设置(原始))
    return 结果


class 账号设置配置(BaseModel):
    '账号设置插件自己的配置：问卷选项与上手引导进度'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    联系:联系配置模型=Field(default_factory=联系配置模型,description='反馈问卷的地址与来源')
    引导:上手引导进度=Field(default_factory=上手引导进度,description='设备本地的上手引导进度')

    def 转字典(自身)->dict:
        '收成浏览器侧认的扁平字典：两套字段键不重叠，直接并起来'
        结果=自身.联系.model_dump(by_alias=True)
        结果.update(自身.引导.model_dump(by_alias=True))
        return 结果


class 账号设置界面插件:
    '把问卷选项交给网页壳，关掉设置自动呈现，并登记账号界面'
    依赖=['slots','accountController','theme','configForms']
    Config=账号设置配置

    def __init__(自身,上下文:上下文,配置值:账号设置配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值.转字典()
        if 客户端版本() is None:
            raise 账号设置错误('账号界面需要部署提供客户端版本（DSH_CLIENT_VERSION）')
        def 接线(子上下文:上下文):
            '有 settings 时关掉自动呈现'
            def 挂()->可调用:
                'auto:false 绑到本纤程'
                return 子上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            子上下文.副作用(挂)
        上下文.依赖启动(['settings'],接线)
        登记界面(上下文,配置值)

        def 接页面(页面:页面):
            '页面挂上后补做账号侧的桌面与原生平台登记'
            上手引导凭据.记下页面(页面)

        def 订页面到达()->可调用:
            '页面到达时补做登记，插件卸载时退订'
            return 页面装备时执行(接页面)
        上下文.副作用(订页面到达,'ui-account: page arrival')

default=账号设置界面插件
