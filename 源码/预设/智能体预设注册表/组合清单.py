'插件行清单：从声明展平出来，或从已挂载的树读实际状态'
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 纤程状态
from ...依赖.工具 import 是否表达式节点,取表达式
from .定义 import 查找插件行问题
from .异常 import 预设注册表错误

__all__=['声明行清单','挂载行清单','活动模块清单']

条件态='conditional'#声明里的 !!js 禁用项在激活前无法定性，记成这个标记
_未写=object()#可选键没写时的标记，成字典时不带这个键

@数据类(frozen=True)
class 声明行:
    '激活前展平的一行。条件没写时不进字典'
    编号:object
    模块名:str
    启用:object
    条件:object=_未写

    def 成字典(自身):
        '注册表仍按原键读'
        结果={'entryId':自身.编号,'moduleName':自身.模块名,'enabled':自身.启用}
        if 自身.条件 is not _未写:
            结果['condition']=自身.条件
        return 结果

@数据类(frozen=True)
class 挂载行:
    '已挂载树的一行。条件和纤程状态没写时不进字典'
    编号:object
    模块名:str
    启用:object
    条件:object=_未写
    纤程状态:object=_未写

    def 成字典(自身):
        '注册表仍按原键读'
        结果={'entryId':自身.编号,'moduleName':自身.模块名,'enabled':自身.启用}
        if 自身.条件 is not _未写:
            结果['condition']=自身.条件
        if 自身.纤程状态 is not _未写:
            结果['fiberState']=自身.纤程状态
        return 结果

@数据类(frozen=True)
class 活动模块:
    '仍在运行的模块。基准没写时不进字典'
    模块名:str
    用宿主基准:bool
    基准:object=_未写

    def 成字典(自身):
        '注册表仍按原键读'
        结果={'moduleName':自身.模块名,'useHostBase':自身.用宿主基准}
        if 自身.基准 is not _未写:
            结果['baseUrl']=自身.基准
        return 结果

def 声明行清单(行列表):
    '激活前把声明展平成行清单。组行只提供结构，子行才进清单'
    问题=查找插件行问题(行列表)
    if 问题 is not None:
        raise 预设注册表错误(问题)
    行清单=[]
    _展平声明(行列表,False,行清单)
    return [行.成字典() for 行 in 行清单]

def _展平声明(行列表,祖先禁用态,行清单):
    '递归展平。祖先组的禁用态传下来与本行合并'
    for 行 in 行列表:
        本行禁用态=_禁用态(行['disabled'] if 'disabled' in 行 else None)
        禁用态=_合并禁用态(祖先禁用态,本行禁用态)
        if 'group' in 行 and 行['group'] is True:
            _展平声明(行['config'] if 'config' in 行 else [],禁用态,行清单)
            continue
        条件=_未写
        禁用项=行['disabled'] if 'disabled' in 行 else None
        if 是否表达式节点(禁用项):
            条件=取表达式(禁用项)
        行清单.append(声明行(_条目编号(行),行['name'],_启用态(禁用态),条件))

def _禁用态(禁用值):
    '一行 disabled 的贡献：表达式留给挂载时才定，其余按真假'
    if 是否表达式节点(禁用值):
        return 条件态
    return bool(禁用值)

def _合并禁用态(祖先禁用态,本行禁用态):
    '按加载器规则合并：任一为真则禁用，否则任一条件态则条件态'
    if 祖先禁用态 is True or 本行禁用态 is True:
        return True
    if 祖先禁用态==条件态 or 本行禁用态==条件态:
        return 条件态
    return False

def _启用态(禁用态):
    '清单里的 enabled 三态：真、假、条件'
    if 禁用态 is True:
        return False
    if 禁用态==条件态:
        return 条件态
    return True

def _条目编号(行):
    '声明里的 entryId，没有就为空'
    编号=行['id'] if 'id' in 行 else None
    if isinstance(编号,str) and 编号!='':
        return 编号
    return None

def 挂载行清单(树):
    '已挂载树按加载器顺序给出的插件行。编号去掉所属前缀，便于与声明对照'
    行清单=[]
    拥有=树.所属上下文.纤程.插件配置
    前缀='' if 拥有 is None else 拥有.编号+':'
    for 插件配置对象 in 树.列出插件配置():
        if 'group' in 插件配置对象.选项 and 插件配置对象.选项['group']:
            continue
        编号=插件配置对象.编号
        条件=_未写
        禁用项=插件配置对象.选项['disabled'] if 'disabled' in 插件配置对象.选项 else None
        if 是否表达式节点(禁用项):
            条件=取表达式(禁用项)
        纤程状态值=_未写
        if 插件配置对象.纤程 is not None:
            纤程状态值=插件配置对象.纤程.状态
        行清单.append(挂载行(
            编号[len(前缀):] if 编号.startswith(前缀) else 编号,
            插件配置对象.选项['name'],
            not 插件配置对象.已禁用,
            条件,
            纤程状态值,
        ))
    return [行.成字典() for 行 in 行清单]

def 活动模块清单(树):
    '仍在运行的非组行，含解析其包身份要用的基准'
    模块清单=[]
    for 插件配置对象 in 树.列出插件配置():
        是组='group' in 插件配置对象.选项 and 插件配置对象.选项['group']
        if 是组 or 插件配置对象.已禁用:
            continue
        纤程=插件配置对象.纤程
        if 纤程 is None or 纤程.状态!=纤程状态.已激活:
            continue
        拥有树=插件配置对象.父组.所属树
        基准=拥有树.所属上下文.基准网址
        基准值=_未写 if 基准 is None else 基准
        模块清单.append(活动模块(插件配置对象.选项['name'],拥有树 is 树,基准值))
    return [行.成字典() for 行 in 模块清单]
