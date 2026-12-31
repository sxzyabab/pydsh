'装载页规格、规格读取与装载控制的只读查询'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...启动.插件装载 import 官方PyPI索引,PyPI镜像索引
lazy from ..ui_槽位 import 登记表工具
lazy from .异常 import 远程应答错误
lazy from .装载存储 import (
    运行记录,注册表组,组合包快照,注册表尝试,官方注册表选择,自填注册表选择,
    注册表工具,服务结果工具,变化事件,覆盖提示,取消提示,重启用提示,刷新失败提示,安装结果提示,
)
lazy from .常量 import 始终展示,更多包
if 仅类型检查:
    from ..ui_设置 import 配置表单
    from .装载存储 import 装载快照,注册表选择,注册表读取

__all__=[
    '装载页规格','配置账本槽','插件标签槽',
]

配置账本槽=('plugins.item','plugins.bundle.config','plugins.row.config')#配置账本读的三处席位
插件标签槽='plugins.tab'#插件标签读的席位


@数据类(frozen=True)
class 插件配置项:
    '槽位登记收成的一条标识和标签'
    标识:str
    标签:str


@数据类(frozen=True)
class 插件配置账本:
    '插件条目、组合包配置键与行配置键'
    条目:tuple
    组合包:tuple
    行配置键:tuple


class 槽位账本工具:
    '从一个槽位面现读配置账本与插件标签，每次调用都重新读'

    @staticmethod
    def 键列(槽位:object,名:str)->tuple:
        '这一槽里带 key 的登记'
        键列=[]
        for 条目 in 槽位.读条目(名):
            选项=条目['options']
            键=选项.get('key')
            if 键 is not None and 键 not in 键列:
                键列.append(键)
        return tuple(键列)

    @staticmethod
    def 账本(槽位:object)->插件配置账本:
        '配置账本：插件条目、组合包与行的配置键。每次从槽位现读'
        条目列=[]
        for 条目 in 槽位.读条目('plugins.item'):
            选项=条目['options']
            身份=选项['id'] if 选项.get('id') is not None else ''
            标签=登记表工具.解析槽标签(选项.get('label'))
            条目列.append(插件配置项(标识=身份,标签='' if 标签 is None else 标签))
        return 插件配置账本(
            条目=tuple(条目列),
            组合包=槽位账本工具.键列(槽位,'plugins.bundle.config'),
            行配置键=槽位账本工具.键列(槽位,'plugins.row.config'),
        )

    @staticmethod
    def 标签(槽位:object)->tuple:
        '插件页的标签行。每次从槽位现读'
        列=[]
        for 条目 in 槽位.读条目(插件标签槽):
            选项=条目['options']
            身份=选项['id'] if 选项.get('id') is not None else ''
            标签=登记表工具.解析槽标签(选项.get('label'))
            列.append(插件配置项(标识=身份,标签='' if 标签 is None else 标签))
        return tuple(列)


class 可选包次序工具:
    '可选组合包的展示次序：始终展示的在前，未点名的居中，更多列表垫后'

    @staticmethod
    def 秩(名称:str)->int:
        '这个包在列表里的位置'
        始终=始终展示.index(名称) if 名称 in 始终展示 else -1
        if 始终>=0:
            return 始终
        垫后=更多包.index(名称) if 名称 in 更多包 else -1
        if 垫后<0:
            return len(始终展示)
        return len(始终展示)+1+垫后


@数据类(frozen=True)
class 装载页规格:
    '插件装载页这一轮要画的东西。渲染只读这里'
    控制器:object
    槽位:object
    设置控制器:object
    装载存储:object
    设视图:可调用
    设标签:可调用
    确保读取宿主:可调用
    渲染槽:可调用
    解析文本:可调用
    刷新插件:可调用
    打开安装:可调用
    从标签安装:可调用
    关闭安装:可调用
    编辑安装规格:可调用
    运行安装:可调用
    切换注册表选项:可调用
    选择注册表:可调用
    更换注册表:可调用
    使用镜像:可调用
    允许构建:可调用
    取消安装:可调用
    核对安装:可调用
    切换安装详情:可调用
    启用已安装:可调用
    清高亮:可调用
    设启用:可调用
    更新包:可调用
    卸载包:可调用
    执行待确认动作:可调用
    取消确认:可调用
    设行启用:可调用
    关掉提示:可调用
    取配置表单:可调用
    页面能力:object

    @classmethod
    def 从份额(类,属性:dict)->装载页规格:
        '渲染前只收对照表里的键，页面和 window 不进来。缺了就抛且不设缺省，缺的是装配进来的回调'
        if type(属性) is not dict:
            raise TypeError('插件装载页份额必须是 dict')
        对应=(
            ('控制器','控制器'),
            ('槽位','槽位'),
            ('设置控制器','设置控制器'),
            ('装载存储','装载存储'),
            ('设视图','设视图'),
            ('设标签','设标签'),
            ('确保读取宿主','ensure'),
            ('渲染槽','renderSlot'),
            ('解析文本','resolveText'),
            ('刷新插件','refresh'),
            ('打开安装','openInstall'),
            ('从标签安装','installFrom'),
            ('关闭安装','closeInstall'),
            ('编辑安装规格','editInstallSpec'),
            ('运行安装','runInstall'),
            ('切换注册表选项','toggleRegistryOptions'),
            ('选择注册表','chooseRegistry'),
            ('更换注册表','changeRegistry'),
            ('使用镜像','使用镜像'),
            ('允许构建','approveBuildsAndRetry'),
            ('取消安装','cancelInstall'),
            ('核对安装','reconcileInstall'),
            ('切换安装详情','toggleInstallDetails'),
            ('启用已安装','enableInstalled'),
            ('清高亮','clearHighlight'),
            ('设启用','setEnabled'),
            ('更新包','update'),
            ('卸载包','uninstall'),
            ('执行待确认动作','confirm'),
            ('取消确认','cancelConfirm'),
            ('设行启用','setRowEnabled'),
            ('关掉提示','dismissNotice'),
            ('取配置表单','configForm'),
            ('页面能力','页面能力'),
        )
        值={}
        for 字段,键 in 对应:
            if 键 not in 属性:
                raise ValueError('插件装载页份额缺少 '+键)
            值[字段]=属性[键]
        return 类(**值)


class 装载控制查询:
    '装载控制的只读查询与状态发布混入'

    def 读快照(自身)->装载快照:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 订插件(自身,监听:可调用)->可调用:
        '装载状态换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(变化事件,监听)

    def 下一提示(自身)->int:
        '下一条提示的序号'
        自身.提示序号=自身.提示序号+1
        return 自身.提示序号

    def 注入(自身,解析文本:可调用)->dict:
        '构造席位登记注入的面。状态由控制器、槽位与设置控制器给出，订阅走事实名'
        return {
            'resolveText':解析文本,
            '设置控制器':自身.上下文.获取服务('settings',False),
            '控制器':自身,
            '槽位':自身.上下文.slots.只读面(),
            'configForm':自身.取配置表单,
            'ensure':自身.确保,
            'refresh':自身.刷新,
            'openInstall':自身.打开安装,
            'installFrom':自身.从标签安装,
            'closeInstall':自身.关闭安装,
            'editInstallSpec':自身.编辑安装规格,
            'runInstall':自身.跑安装,
            'toggleRegistryOptions':自身.切换注册表选项,
            'chooseRegistry':自身.选择注册表,
            'changeRegistry':自身.更换注册表,
            '使用镜像':自身.改用镜像,
            'approveBuildsAndRetry':自身.允许构建并重试,
            'cancelInstall':自身.取消安装,
            'reconcileInstall':自身.核对安装,
            'toggleInstallDetails':自身.切换安装详情,
            'enableInstalled':自身.启用已安装,
            'clearHighlight':自身.清高亮,
            'setEnabled':自身.设启用,
            'update':自身.更新,
            'uninstall':自身.卸载,
            'confirm':自身.确认,
            'cancelConfirm':自身.取消确认,
            'setRowEnabled':自身.设行启用,
            'dismissNotice':自身.关掉提示,
        }

    def 取配置表单(自身,入口标识:str)->配置表单:
        '按 Host 入口取配置表单'
        return 自身.上下文.configForms.get(入口标识)

    def 安装进度(自身,进度:dict):
        '跟随 Host 对本对话框安装的取消窗口'
        安装=自身.状态.安装
        if 安装.请求标识!=进度['requestId'] or not 安装.是否待决():
            return
        请求=自身.请求
        if 请求 is None:
            return
        请求.已确认=True
        if 安装.阶段=='applying':
            return
        if 进度['phase']=='installing' and 请求.取消 is not None:
            if 请求.取消.等待开始 is True:
                自身.发送取消(请求,请求.取消)
            return
        安装.阶段='running' if 进度['phase']=='installing' else 进度['phase']
        尝试=进度.get('attempt')
        if 尝试 is not None:
            已有=() if 安装.尝试 is None else 安装.尝试.注册表列
            安装.尝试=注册表尝试(注册表列=已有+(尝试['registry'],),总数=尝试['total'])
        自身.上下文.广播(变化事件)

    def 当前注册表读取(自身,读取:注册表读取)->bool:
        '这份读取是否仍属于当前对话框'
        return 自身.已拆除 is not True and 自身.注册表读取 is 读取

    def 读注册表(自身,读取:注册表读取):
        '读 Host 提供的源。人没改过选择时，空的官方源可以改成更快的镜像'
        def 列出注册表()->object:
            '请 Host 列出可用的安装源'
            return 自身.上下文.pluginManager.列出注册表()
        应答=服务结果工具.收取(列出注册表)
        安装=自身.状态.安装
        if not 自身.当前注册表读取(读取) or 安装.打开 is not True or 应答.get('ok') is not True:
            return
        组=注册表组.从宿主(应答['value'])
        记得=自身.注册表记忆
        未动=安装.注册表 is 读取.选择 and 安装.阶段 in ('idle','checking')
        if 未动:
            读取.选择=自身.对照记忆(记得,组)
        安装.注册表组=组
        if 未动:
            安装.注册表=读取.选择
        自身.上下文.广播(变化事件)
        镜像=自身.可换镜像(组)
        if not 未动 or 记得 is not None or 镜像 is None:
            return
        def 探测最快()->str|None:
            '请宿主探测最快的安装源'
            return 自身.上下文.pluginRegistryProbe.最快()
        最快=服务结果工具.收取(探测最快)
        当前=自身.状态.安装
        if not 自身.当前注册表读取(读取) or 当前.打开 is not True:
            return
        if 当前.阶段 not in ('idle','checking') or 当前.注册表 is not 读取.选择:
            return
        if 最快.get('ok') is not True or 最快.get('value')!=镜像.首问注册表():
            return
        读取.选择=镜像
        当前.注册表=镜像
        自身.上下文.广播(变化事件)

    @staticmethod
    def 对照记忆(记得:注册表选择|None,组:注册表组)->注册表选择:
        '把上次用过的源对到这次 Host 给出的列表上。对不上就留成自填'
        if 记得 is None:
            return 官方注册表选择(注册表=组.首源)
        if isinstance(记得,自填注册表选择) or 记得.首问注册表() is None:
            return 记得
        键=注册表工具.键(记得.首问注册表(),组.已解析)
        for 选择 in 注册表工具.提供(组):
            if 选择.键(组.已解析)==键:
                return 选择
        return 自填注册表选择(网址=记得.首问注册表())

    @staticmethod
    def 可换镜像(组:注册表组)->官方注册表选择|None:
        '官方源为空、回退里有 PyPI 镜像时给出它，否则没有'
        if 组.首源 is not None or 组.已解析 is None:
            return None
        if 注册表工具.键(组.已解析,None)!=官方PyPI索引:
            return None
        if PyPI镜像索引 not in 组.回退:
            return None
        return 官方注册表选择(注册表=PyPI镜像索引)

    def 追加日志(自身,块:dict):
        '把属于这次安装的日志折进 pnpm 命令。结束后的最后一块仍更新已有运行'
        安装=自身.状态.安装
        if 块['requestId']!=安装.请求标识:
            return
        if 安装.请求标识 is not None and 安装.阶段 in ('starting','cancelling','unconfirmed'):
            自身.安装进度({'requestId':安装.请求标识,'phase':'installing'})
            安装=自身.状态.安装
        序号=0
        下标=-1
        for 运行 in 安装.运行表:
            if 运行.任务标识==块['jobId']:
                下标=序号
                break
            序号=序号+1
        if 下标==-1 and not 安装.是否待决():
            return
        退出码=块.get('exitCode')
        结束='exitCode' in 块#结束的那一块带这个键，值可能是 None
        if 下标==-1:
            新运行=运行记录(
                任务标识=块['jobId'],命令行=' '.join(块['argv']),目录=块['cwd'],输出=块['text'],
            )
            if 结束:
                新运行=新运行.结束(退出码)
            安装.运行表=安装.运行表+(新运行,)
        else:
            运行表=[]
            序号=0
            for 运行 in 安装.运行表:
                if 序号==下标:
                    接上=运行.接输出(块['text'])
                    运行表.append(接上.结束(退出码) if 结束 else 接上)
                else:
                    运行表.append(运行)
                序号=序号+1
            安装.运行表=tuple(运行表)
        自身.上下文.广播(变化事件)

    def 加载(自身):
        '读组合包和行。正在读时记一次结束后再跑'
        if 自身.已拆除:
            return
        自身.核对安装()
        if 自身.飞行中:
            自身.再跑=True
            return
        自身.飞行中=True
        try:
            自身.读取()
        finally:
            自身.飞行中=False

    def 结算刷新(自身):
        '只在拆除前发布刷新结果'
        if 自身.已拆除:
            return
        失败=自身.状态.状态=='error'
        if 失败 and 自身.有缓存:
            自身.状态.状态='ready'
            自身.状态.刷新状态='idle'
            自身.状态.提示=刷新失败提示(序号=自身.下一提示())
            自身.上下文.广播(变化事件)
            return
        自身.状态.刷新状态='failed' if 失败 else 'idle'
        自身.上下文.广播(变化事件)

    def 读取(自身):
        '合并重叠的读取'
        while True:
            自身.再跑=False
            自身.代次=自身.代次+1
            代次=自身.代次
            if 自身.状态.状态=='idle':
                自身.状态.状态='loading'
                自身.上下文.广播(变化事件)
            def 列清单()->object:
                '请 Host 列出插件库存'
                return 自身.上下文.pluginInventory.列出()
            清单=服务结果工具.收取(列清单)
            if 代次!=自身.代次:
                return
            if 清单.get('ok') is not True:
                自身.状态.状态='error'
                自身.上下文.广播(变化事件)
                if 自身.再跑:
                    continue
                return
            if 清单['value'].管理可用 is not True:
                自身.有缓存=False
                自身.状态.状态='unavailable'
                自身.状态.包表=()
                自身.上下文.广播(变化事件)
                if 自身.再跑:
                    continue
                return
            def 列组合包()->object:
                '请 Host 列出组合包'
                return 自身.上下文.pluginManager.列出组合包()
            def 列插件()->object:
                '请 Host 列出插件'
                return 自身.上下文.pluginManager.列出插件()
            组合=服务结果工具.收取(列组合包)
            插件=服务结果工具.收取(列插件)
            if 代次!=自身.代次:
                return
            if 组合.get('ok') is not True or 插件.get('ok') is not True:
                自身.状态.状态='error'
                自身.上下文.广播(变化事件)
                if 自身.再跑:
                    continue
                return
            包表=[组合包快照.从宿主(项,插件['value']) for 项 in 组合['value']]
            自身.有缓存=True
            刷新态=自身.状态.刷新状态
            自身.状态.状态='ready'
            自身.状态.刷新状态='refreshing' if 刷新态=='refreshing' else 'idle'
            自身.状态.包表=tuple(sorted(包表,key=组合包快照.排序键))
            自身.上下文.广播(变化事件)
            if not 自身.再跑:
                return

    def 已应用(自身,应答:dict,包名:str):
        '发布变更结果。拒绝或未能应用则抛出，由跑去报'
        if 应答.get('ok') is not True:
            raise 远程应答错误(应答['error']['message'])
        结果=应答['value']
        应用=结果['application']
        if 应用=='failed':
            错误=结果.get('error')
            诊断='' if 错误 is None else 错误.get('diagnostic') or ''
            码=None if 错误 is None else 错误.get('code')
            不兼容=None if 错误 is None else 错误.get('incompatible')
            raise 远程应答错误(诊断,码,不兼容)
        if 应用=='cancelled':
            自身.状态.提示=取消提示(序号=自身.下一提示())
            自身.上下文.广播(变化事件)
            return
        if 应用=='restart-required':
            自身.状态.提示=重启用提示(包名=包名,原因=结果.get('restartReason'),序号=自身.下一提示())
            自身.上下文.广播(变化事件)
            return
        if 应用=='overridden':
            自身.状态.提示=覆盖提示(包名=包名,序号=自身.下一提示())
            自身.上下文.广播(变化事件)
            return

    def 通知隐藏安装(自身,结果:str):
        '对话框已藏起时，用提示说出安装结果'
        if 自身.状态.安装.打开 is not True:
            自身.状态.提示=安装结果提示(结果=结果,序号=自身.下一提示())
            自身.上下文.广播(变化事件)
