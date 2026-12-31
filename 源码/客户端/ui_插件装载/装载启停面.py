'组合包与行的启停、更新、卸载与确认'
from __future__ import annotations
lazy from .装载存储 import 服务结果工具,动作主体,装载快照

__all__=['装载启停面']


class 装载启停面:
    '对目录里的组合包与行做启停、更新、卸载'

    def 设启用(自身,包名:str,启用:bool):
        '把组合包放入或移出层列表。缺文件且有目标时改为安装'
        包=自身.状态.有包(包名)
        if 启用 is True and 包 is not None and 包.缺文件可装():
            自身.打开目录安装(包,包.安装目标,True)
            return
        def 动作():
            '把启停交给 Host'
            def 设置组合包()->object:
                '请 Host 设置这个组合包的启用'
                return 自身.上下文.pluginManager.设置组合包启用(包名,启用)
            自身.已应用(服务结果工具.收取(设置组合包),包名)
        自身.跑(包名,动作主体(包名=包名,动作='enable' if 启用 else 'disable'),动作)

    def 更新(自身,包名:str):
        '卸掉已安装的包，再装目录给出的版本。未安装则直接装'
        包=自身.状态.有包(包名)
        if 包 is None or 包.安装目标 is None or 包.可得性=='installation':
            return
        if 包.已装 is not True:
            自身.打开目录安装(包,包.安装目标,包.启用)
            return
        def 动作():
            '先卸再装。没有 HMR 时卸下会等重启'
            def 移除组合包()->object:
                '请 Host 移除这个组合包'
                return 自身.上下文.pluginManager.移除组合包(包名)
            卸下=服务结果工具.收取(移除组合包)
            if 卸下.get('ok') is True and 卸下['value'].get('error') is not None and 卸下['value']['error'].get('code')=='stop-profile':
                自身.打开目录安装(包,包.安装目标,包.启用)
                return
            自身.已应用(卸下,包名)
            自身.打开目录安装(包,包.安装目标,包.启用)
        自身.跑(包名,动作主体(包名=包名,动作='uninstall'),动作)

    def 卸载(自身,包名:str):
        '先请人确认，再从 profile 移除'
        def 待做():
            '确认后执行卸载'
            def 动作():
                '确认并移除'
                def 移除组合包()->object:
                    '请 Host 移除这个组合包'
                    return 自身.上下文.pluginManager.移除组合包(包名)
                自身.已应用(服务结果工具.收取(移除组合包),包名)
            自身.跑(包名,动作主体(包名=包名,动作='uninstall'),动作)
        自身.待确认=待做

    def 确认(自身):
        '执行待确认动作'
        待做=自身.待确认
        自身.待确认=None
        if 待做 is not None:
            待做()

    def 取消确认(自身):
        '放下待确认动作'
        自身.待确认=None

    def 设行启用(自身,入口标识:str,启用:bool):
        '启停组合包的一行'
        def 动作():
            '把行的启停交给 Host'
            def 设置插件()->object:
                '请 Host 设置这个入口的启用'
                return 自身.上下文.pluginManager.设置插件启用(入口标识,启用)
            自身.已应用(服务结果工具.收取(设置插件),入口标识)
        自身.跑(装载快照.行键(入口标识),动作主体(包名=入口标识,动作='rowEnable' if 启用 else 'rowDisable'),动作)
