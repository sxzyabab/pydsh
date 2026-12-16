'组合包与行走的启停、更新、卸载与确认'
from .装载存储 import 变化事件, 服务结果, 行键

__all__=['装载启停面']

class 装载启停面:
    '对目录里的组合包与行做启停、更新、卸载'

    def 设启用(自身,包名,启用):
        '把组合包放入或移出层列表。缺文件且有目标时改为安装'
        包=None
        for 项 in 自身.状态.包表:
            if 项['name']==包名:
                包=项
                break
        if 启用 is True and 包 is not None and 包.get('availability')=='missing' and 包.get('installTarget') is not None:
            自身.打开目录安装(包,包['installTarget'],True)
            return
        def 动作():
            '把启停交给 Host'
            def 设置组合包():
                '请 Host 设置这个组合包的启用'
                return 自身.上下文.pluginManager.设置组合包启用(包名,启用)
            结果=服务结果(设置组合包)
            自身.已应用(结果,包名)
        自身.跑(包名,{'packageName':包名,'action':'enable' if 启用 else 'disable'},动作)

    def 更新(自身,包名):
        '卸掉已安装的包，再装目录给出的版本。未安装则直接装'
        包=None
        for 项 in 自身.状态.包表:
            if 项['name']==包名:
                包=项
                break
        目标=None if 包 is None else 包.get('installTarget')
        if 包 is None or 目标 is None or 包.get('availability')=='installation':
            return
        if 包.get('installed') is not True:
            自身.打开目录安装(包,目标,包['enabled'])
            return
        def 动作():
            '先卸再装。没有 HMR 时卸下会等重启'
            def 移除组合包():
                '请 Host 移除这个组合包'
                return 自身.上下文.pluginManager.移除组合包(包名)
            卸下=服务结果(移除组合包)
            if 卸下.get('ok') is True and 卸下['value'].get('error') is not None and 卸下['value']['error'].get('code')=='stop-profile':
                自身.打开目录安装(包,目标,包['enabled'])
                return
            自身.已应用(卸下,包名)
            自身.打开目录安装(包,目标,包['enabled'])
        自身.跑(包名,{'packageName':包名,'action':'uninstall'},动作)

    def 卸载(自身,包名):
        '先请人确认，再从 profile 移除'
        def 待做():
            '确认后执行卸载'
            def 动作():
                '确认并移除'
                def 移除组合包():
                    '请 Host 移除这个组合包'
                    return 自身.上下文.pluginManager.移除组合包(包名)
                自身.已应用(服务结果(移除组合包),包名)
            自身.跑(包名,{'packageName':包名,'action':'uninstall'},动作)
        自身.待确认=待做
        自身.状态.待确认卸载={'action':'uninstall','packageName':包名}
        自身.上下文.广播(变化事件)

    def 确认(自身):
        '执行待确认动作'
        待做=自身.待确认
        自身.待确认=None
        自身.状态.待确认卸载=None
        自身.上下文.广播(变化事件)
        if 待做 is not None:
            待做()

    def 取消确认(自身):
        自身.待确认=None
        自身.状态.待确认卸载=None
        自身.上下文.广播(变化事件)

    def 设行启用(自身,入口标识,启用):
        '启停组合包的一行'
        def 动作():
            '把行的启停交给 Host'
            def 设置插件():
                '请 Host 设置这个入口的启用'
                return 自身.上下文.pluginManager.设置插件启用(入口标识,启用)
            结果=服务结果(设置插件)
            自身.已应用(结果,入口标识)
        自身.跑(行键(入口标识),{'packageName':入口标识,'action':'rowEnable' if 启用 else 'rowDisable'},动作)
