'从宿主清单和本页已加载集合推导看得见的三种状态'

__all__=['查找包元','可见状态','清单变了','运行卡变了','主视图变了']
清单变了='ui-cordis/inventory-changed'#入口 清单源.发布 广播
运行卡变了='ui-cordis/run-cards-changed'#入口 运行卡仓.观察 广播
主视图变了='ui-session/main-view-changed'#uiSession.发布主视图 广播

def 查找包元(行,包标识):
    '在插件行里找出这个不可变包。没有则是 None'
    for 包 in 行['packages']:
        if 包['packageId']==包标识:
            return 包
    return None

def 可见状态(行,包标识,已加载):
    'idle、client-pending 或 running。已加载是本页现场行'
    运行=行.get('activeRun')
    if 运行 is None or 运行.get('packageId')!=包标识:
        return 'idle'
    包=查找包元(行,包标识)
    if 包 is None or 包.get('hasClientHalf') is not True:
        return 'running'
    运行号=运行.get('pluginRunId')
    for 现场 in 已加载:
        if 现场.get('pluginId')==行['pluginId'] and 现场.get('packageId')==包标识 and 现场.get('pluginRunId')==运行号:
            return 'running'
    return 'client-pending'
