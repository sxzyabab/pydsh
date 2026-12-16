'当前加载器插件条目的只读投影'
from ...依赖.cordis import 服务

__all__=['读取插件清单','插件清单网关']

#已拆除对外不报阶段名。下标就是纤程状态数值
纤程阶段表=('pending','loading','active','failed',None,'unloading')

def 读取插件清单(上下文):
    '读取当前加载器条目，以及可选的预设组合。不另做缓存'
    #group 条目不进清单
    条目列表=[]
    包表=上下文.获取服务('pluginPackages')
    加载器=上下文.加载器
    for 条目 in 加载器.列出插件配置():
        if 条目.选项.get('group'):
            continue
        纤程=条目.纤程
        if 纤程 is None:
            阶段=None
        else:
            阶段=纤程阶段表[纤程.状态]
        清单行={
            'entryId':条目.编号,
            'moduleName':条目.选项['name'],
            'enabled':not 条目.已禁用,
            'fiberPhase':阶段,
        }
        #失败时把异常收成诊断，有基准再附包元数据
        if 纤程 is not None and 阶段=='failed':
            try:
                纤程.等待()
            except Exception as 错误:
                清单行['diagnostic']=str(错误)
        基准=条目.父组.所属树.所属上下文.基准网址
        if 基准 is not None and 包表 is not None:
            展示元=包表.元属于(条目.选项['name'],基准)
            if 展示元 is not None:
                清单行['meta']=展示元
        条目列表.append(清单行)
    #没有插件管理器就不声明管理可用
    预设=上下文.获取服务('agentPresets')
    if 上下文.获取服务('pluginManager') is None:
        管理={}
    else:
        管理={'managementAvailable':True}
    if 预设 is None:
        return {'entries':条目列表,**管理}
    #预设行同样把 fiberState 换成 fiberPhase，再附包元数据
    智能体预设=[]
    根基准=上下文.基准网址
    for 组合 in 预设.组合体库存清单():
        行列表=[]
        for 组合行 in 组合['rows']:
            if 'fiberState' in 组合行:
                纤程状态=组合行['fiberState']
            else:
                纤程状态=None
            投影={键:值 for 键,值 in 组合行.items() if 键!='fiberState'}
            if 纤程状态 is None:
                投影['fiberPhase']=None
            else:
                投影['fiberPhase']=纤程阶段表[纤程状态]
            if 根基准 is not None and 包表 is not None:
                展示元=包表.元属于(组合行['moduleName'],根基准)
                if 展示元 is not None:
                    投影['meta']=展示元
            行列表.append(投影)
        智能体预设.append({**组合,'rows':行列表})
    return {'entries':条目列表,'agentPresets':智能体预设,**管理}

class 插件清单网关(服务):
    '本树直接读加载器当前非 group 条目状态'
    依赖=['加载器']

    def __init__(自身,上下文,配置值=None):
        '以 pluginInventory 登记。加载器传入的配置本服务不读'
        super().__init__(上下文,'pluginInventory')

    def list(自身):
        '每次调用直接读加载器'
        return 读取插件清单(自身.所属上下文)

default=插件清单网关
