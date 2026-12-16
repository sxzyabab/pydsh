'装载页规格、规格读取与装载控制的只读查询混入'
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from ...启动.插件装载 import (
    官方npm注册表,
    npmmirror注册表,
    规范化注册表,
)
from ..ui_槽位 import 解析槽标签
from .异常 import 远程应答错误
from .装载存储 import (
    服务结果,
    注册表键,
    提供的注册表,
    是否安装待决,
    排序键,
    变化事件,
)
from .常量 import 始终展示,更多包

__all__=[
    '装载页规格','读装载页规格','配置账本槽','插件标签槽',
    '读配置账本','读插件标签',
    '可选包秩',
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
    条目:list
    组合包:set
    行配置键:set


def 配置键(槽位,名):
    '这一槽里带 key 的登记'
    键集=set()
    for 条目 in 槽位.读条目(名):
        选项=条目['options']
        if 选项.get('key') is not None:
            键集.add(选项['key'])
    return 键集

def 读配置账本(槽位):
    '配置账本：插件条目、组合包与行的配置键。每次从槽位现读'
    条目列=[]
    for 条目 in 槽位.读条目('plugins.item'):
        选项=条目['options']
        身份=选项['id'] if 选项.get('id') is not None else ''
        标签=解析槽标签(选项.get('label'))
        条目列.append(插件配置项(标识=身份,标签='' if 标签 is None else 标签))
    return 插件配置账本(
        条目=条目列,
        组合包=配置键(槽位,'plugins.bundle.config'),
        行配置键=配置键(槽位,'plugins.row.config'),
    )

def 读插件标签(槽位):
    '插件页的标签行。每次从槽位现读'
    列=[]
    for 条目 in 槽位.读条目(插件标签槽):
        选项=条目['options']
        身份=选项['id'] if 选项.get('id') is not None else ''
        标签=解析槽标签(选项.get('label'))
        列.append(插件配置项(标识=身份,标签='' if 标签 is None else 标签))
    return 列

def 可选包秩(名称):
    '始终展示的在前，未点名的居中，更多列表垫后'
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

def 读装载页规格(属性):
    '渲染前只收对照表里的键，页面和 window 不进来。缺了就抛且不设缺省，缺的是装配进来的回调'
    # 不是 dict 就拒绝
    if type(属性) is not dict:
        raise TypeError('插件装载页份额必须是 dict')
    # 对照表里的键逐个抄入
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
    return 装载页规格(**值)

class 装载控制查询:
    '装载控制的只读查询与状态发布混入'

    def 读快照(自身):
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 订插件(自身,监听):
        '装载状态换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(变化事件,监听)

    def 下一提示(自身):
        '下一条提示的序号'
        自身.提示序号=自身.提示序号+1
        return 自身.提示序号

    def 注入(自身,解析文本):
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

    def 取配置表单(自身,入口标识):
        '按 Host 入口取配置表单'
        return 自身.上下文.configForms.get(入口标识)

    def 安装进度(自身,进度):
        '跟随 Host 对本对话框安装的取消窗口'
        安装=自身.状态.安装
        if 安装.请求标识!=进度['requestId'] or not 是否安装待决(安装.阶段):
            return
        请求=自身.请求
        if 请求 is None:
            return
        请求['acknowledged']=True
        if 安装.阶段=='applying':
            return
        if 进度['phase']=='installing' and 请求.get('cancellation') is not None:
            if 请求['cancellation'].get('waitingForStart') is True:
                自身.发送取消(请求,请求['cancellation'])
            return
        安装.阶段='running' if 进度['phase']=='installing' else 进度['phase']
        尝试=进度.get('attempt')
        if 尝试 is not None:
            已有=[] if 安装.尝试 is None else list(安装.尝试['registries'])
            安装.尝试={'registries':已有+[尝试['registry']],'total':尝试['total']}
        自身.上下文.广播(变化事件)

    def 当前注册表读取(自身,读取):
        '这份读取是否仍属于当前对话框'
        return 自身.已拆除 is not True and 自身.注册表读取 is 读取

    def 读注册表(自身,读取):
        '读 Host 提供的源。人没改过选择时，空的官方源可以改成更快的镜像'
        # 向 Host 要源列表，过期或对话框已关就停
        def 列出注册表():
            '请 Host 列出可用的安装源'
            return 自身.上下文.pluginManager.列出注册表()
        应答=服务结果(列出注册表)
        安装=自身.状态.安装
        if not 自身.当前注册表读取(读取) or 安装.打开 is not True or 应答.get('ok') is not True:
            return
        # 用记忆对照提供的源
        记得=自身.注册表记忆
        未动=安装.注册表 is 读取['choice'] and 安装.阶段 in ('idle','checking')
        if 未动:
            if 记得 is None:
                读取['choice']={'kind':'offered','registry':应答['value']['registry']}
            elif 记得['kind']=='custom' or 记得['registry'] is None:
                读取['choice']=记得
            else:
                键=注册表键(记得['registry'],应答['value'].get('resolved'))
                命中=None
                for 注册表 in 提供的注册表(应答['value']):
                    if 注册表键(注册表,应答['value'].get('resolved'))==键:
                        命中=注册表
                        break
                if 命中 is None:
                    读取['choice']={'kind':'custom','url':记得['registry']}
                else:
                    读取['choice']={'kind':'offered','registry':命中}
        安装.注册表组=应答['value']
        if 未动:
            安装.注册表=读取['choice']
        自身.上下文.广播(变化事件)
        # 官方源为空时，探测最快镜像再换上
        值=应答['value']
        镜像=None
        if 值['registry'] is None and 值.get('resolved') is not None:
            try:
                规范=规范化注册表(值['resolved'])
            except Exception:
                规范=None
            if 规范==官方npm注册表:
                for 注册表 in 值['fallbackRegistries']:
                    if 注册表==npmmirror注册表:
                        镜像=注册表
                        break
        if not 未动 or 记得 is not None or 镜像 is None:
            return
        def 探测最快():
            '请宿主探测最快的安装源'
            return 自身.上下文.pluginRegistryProbe.最快()
        最快=服务结果(探测最快)
        当前=自身.状态.安装
        if not 自身.当前注册表读取(读取) or 当前.打开 is not True:
            return
        if 当前.阶段 not in ('idle','checking') or 当前.注册表 is not 读取['choice']:
            return
        if not isinstance(最快,dict) or 最快.get('ok') is not True or 最快.get('value')!=镜像:
            return
        读取['choice']={'kind':'offered','registry':镜像}
        当前.注册表=读取['choice']
        自身.上下文.广播(变化事件)

    def 追加日志(自身,块):
        '把属于这次安装的日志折进 pnpm 命令。结束后的最后一块仍更新已有运行'
        # 不是这次安装的块丢掉，启动中先推进度
        安装=自身.状态.安装
        if 块['requestId']!=安装.请求标识:
            return
        if 安装.请求标识 is not None and 安装.阶段 in ('starting','cancelling','unconfirmed'):
            自身.安装进度({'requestId':安装.请求标识,'phase':'installing'})
            安装=自身.状态.安装
        # 按 jobId 找已有运行
        下标=-1
        序=0
        for 运行 in 安装.运行表:
            if 运行['jobId']==块['jobId']:
                下标=序
                break
            序=序+1
        if 下标==-1 and not 是否安装待决(安装.阶段):
            return
        # 新运行整段写入，已有运行只接上这段输出
        结算={}
        if 'exitCode' in 块:
            结算['exitCode']=块['exitCode']
        if 下标==-1:
            运行表=list(安装.运行表)
            运行表.append({
                'jobId':块['jobId'],
                'command':' '.join(块['argv']),
                'cwd':块['cwd'],
                'output':块['text'],
                **结算,
            })
        else:
            运行表=[]
            序=0
            for 运行 in 安装.运行表:
                if 序==下标:
                    运行表.append({**运行,'output':运行['output']+块['text'],**结算})
                else:
                    运行表.append(运行)
                序=序+1
        安装.运行表=运行表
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
            自身.状态.提示={'kind':'refresh-failed','seq':自身.下一提示()}
            自身.上下文.广播(变化事件)
            return
        自身.状态.刷新状态='failed' if 失败 else 'idle'
        自身.上下文.广播(变化事件)

    def 读取(自身):
        '合并重叠的读取'
        while True:
            # 代次加一，空闲就标成正在读
            自身.再跑=False
            自身.代次=自身.代次+1
            代次=自身.代次
            if 自身.状态.状态=='idle':
                自身.状态.状态='loading'
                自身.上下文.广播(变化事件)
            # 清单失败或不可管理就停，重叠则再跑
            def 列清单():
                '请 Host 列出插件库存'
                return 自身.上下文.pluginInventory.list()
            清单=服务结果(列清单)
            if 代次!=自身.代次:
                return
            if 清单.get('ok') is not True:
                自身.状态.状态='error'
                自身.上下文.广播(变化事件)
                if 自身.再跑:
                    continue
                return
            if 清单['value'].get('managementAvailable') is not True:
                自身.有缓存=False
                自身.状态.状态='unavailable'
                自身.状态.包表=[]
                自身.上下文.广播(变化事件)
                if 自身.再跑:
                    continue
                return
            # 组合包和插件拼成包表后发布
            def 列组合包():
                '请 Host 列出组合包'
                return 自身.上下文.pluginManager.列出组合包()
            def 列插件():
                '请 Host 列出插件'
                return 自身.上下文.pluginManager.列出插件()
            组合=服务结果(列组合包)
            插件=服务结果(列插件)
            if 代次!=自身.代次:
                return
            if 组合.get('ok') is not True or 插件.get('ok') is not True:
                自身.状态.状态='error'
                自身.上下文.广播(变化事件)
                if 自身.再跑:
                    continue
                return
            包表=[]
            for 组合包 in 组合['value']:
                行表=[]
                for 行 in 组合包['rows']:
                    活=None
                    if 行.get('entryId') is not None:
                        for 插件项 in 插件['value']:
                            if 插件项['entryId']==行['entryId']:
                                活=插件项
                                break
                    行视图={
                        'rowId':行['rowId'],
                        'moduleName':行['moduleName'],
                        'enabled':False if 活 is None else 活.get('enabled') is True,
                        'phase':None if 活 is None else 活.get('fiberPhase'),
                    }
                    if 行.get('meta') is not None:
                        行视图['meta']=行['meta']
                    if 行.get('entryId') is not None:
                        行视图['entryId']=行['entryId']
                    if 活 is not None and 活.get('readOnlyReason') is not None:
                        行视图['readOnlyReason']=活['readOnlyReason']
                    行表.append(行视图)
                视图={
                    'name':组合包['name'],
                    'official':组合包['official'],
                    'availability':组合包['availability'],
                    'installed':组合包['installed'],
                    'optional':组合包['optional'],
                    'removable':组合包['removable'],
                    'enabled':组合包['enabled'],
                    'rows':行表,
                }
                for 键 in ('installTarget','version','source','description','meta','readOnlyReason','error'):
                    if 组合包.get(键) is not None:
                        视图[键]=组合包[键]
                包表.append(视图)
            自身.有缓存=True
            刷新态=自身.状态.刷新状态
            自身.状态.状态='ready'
            自身.状态.刷新状态='refreshing' if 刷新态=='refreshing' else 'idle'
            自身.状态.包表=sorted(包表,key=排序键)
            自身.上下文.广播(变化事件)
            if not 自身.再跑:
                return

    def 已应用(自身,应答,包名):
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
            自身.状态.提示={'kind':'cancelled','seq':自身.下一提示()}
            自身.上下文.广播(变化事件)
            return
        if 应用=='restart-required':
            自身.状态.提示={'kind':'restart','packageName':包名,'reason':结果.get('restartReason'),'seq':自身.下一提示()}
            自身.上下文.广播(变化事件)
            return
        if 应用=='overridden':
            自身.状态.提示={'kind':'overridden','packageName':包名,'seq':自身.下一提示()}
            自身.上下文.广播(变化事件)
            return

    def 通知隐藏安装(自身,结果):
        '对话框已藏起时，用提示说出安装结果'
        if 自身.状态.安装.打开 is not True:
            自身.状态.提示={'kind':'install','outcome':结果,'seq':自身.下一提示()}
            自身.上下文.广播(变化事件)
