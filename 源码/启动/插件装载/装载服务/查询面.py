'配置档装载的只读面：插件、组合包、注册表与补丁声明'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os,json
from ....依赖.include import 路径转文件url
from ....工具.官方组合包 import 受保护插件 as 受保护模块#组合包名的唯一定义处在 工具.官方组合包
from ...app启动 import 读取配置清单,解析组合包目录,组合条目,加载覆盖补丁,可选组合包
from ...app启动 import 配置补丁路径
from ...app启动 import 组合包补丁路径
from ...app启动 import 读取插件展示信息
from ..安装流程.配置补丁 import 展平配置行,读取配置补丁
from ..安装流程.安装规格 import 依赖规格
from ..注册表与操作.操作 import 组合包清单,读取配置档注册表,读取字符串字段
from ..异常 import 装载失败
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['受保护模块','读取错误消息','构造装载错误','读取插件清单']

def 读取错误消息(错误:object)->str:
    '保留确切诊断，含非 Exception 失败'
    return 错误.args[0] if isinstance(错误,Exception) and len(错误.args)>0 else str(错误)

def 构造装载错误(错误:object)->dict:
    '预期拒绝保留码；其它变为 operation-error 并携带确切诊断'
    if isinstance(错误,装载失败):
        return {'code':错误.拒绝码}
    return {'code':'operation-error','diagnostic':读取错误消息(错误)}

def 读取插件清单(上下文:上下文)->dict:
    '直接读 Loader 当前非组条目；对齐宿主插件清单投影'
    加载器=上下文.loader
    列举=getattr(加载器,'列出插件配置',None)
    插件条目表=[]
    源=列举() if 列举 is not None else []
    for 插件配置 in 源:
        选项=插件配置.选项 if hasattr(插件配置,'选项') else {}
        if 选项.get('group'):
            continue
        编号=插件配置.编号 if hasattr(插件配置,'编号') else 选项.get('id')
        纤程=插件配置.纤程 if hasattr(插件配置,'纤程') else None
        已禁用=插件配置.已禁用 if hasattr(插件配置,'已禁用') else bool(选项.get('disabled'))
        相位=None
        if 纤程 is not None:
            状态=纤程.状态
            相位对照={0:'pending',1:'loading',2:'active',3:'failed',5:'unloading'}
            相位=相位对照.get(状态)#DISPOSED 不在对照表里，所以是 null
        插件条目表.append({
            'entryId':编号,
            'moduleName':选项.get('name'),
            'enabled':not 已禁用,
            'fiberPhase':相位,
        })
    结果={'entries':插件条目表}
    if getattr(上下文,'pluginManager',None) is not None:
        结果['managementAvailable']=True
    return 结果

class _查询面:
    '装载服务的只读面：插件与组合包清单、注册表与补丁声明'

    def 列出插件(自身)->list:
        '读当前插件，含为何不能经配置档补丁改动'
        #补丁行对上活条目；受保护模块和本服务自己标成只读
        配置行表=展平配置行(组合条目([读取配置补丁('dsh',自身.配置档)]))
        快照=读取插件清单(自身.ctx)
        结果=[]
        for 条目 in 快照['entries']:
            实际=None
            for 配置 in 自身.ctx.loader.列出插件配置():
                if 配置.编号==条目['entryId']:
                    实际=配置
                    break
            候选=[配置行 for 配置行 in 配置行表 if 配置行.get('id')==(实际.选项.get('id') if 实际 is not None else None)]
            一条=候选[0] if len(候选)>0 else None
            if 条目['moduleName'] in 受保护模块 or 条目['entryId']==自身.拥有条目标识:
                插件项=dict(条目)
                插件项['readOnlyReason']='management-required'
                结果.append(插件项)
                continue
            #父级不是 include，或补丁行不唯一、名字不符，就不可寻址
            拥有编号=None
            if 实际 is not None:
                父树=实际.父组.所属树 if hasattr(实际,'父组') and 实际.父组 is not None else None
                if 父树 is not None:
                    树纤程=父树.所属上下文.纤程
                    拥有=树纤程.插件配置 if 树纤程 is not None else None
                    拥有编号=拥有.编号 if 拥有 is not None else None
            if (一条 is None or len(候选)>1 or 一条.get('name')!=条目['moduleName']
                    or 拥有编号!='include'):
                插件项=dict(条目)
                插件项['readOnlyReason']='unaddressable'
                结果.append(插件项)
                continue
            插件项=dict(条目)
            插件项['patchId']=一条['id']
            结果.append(插件项)
        return 结果

    def 列出组合包(自身)->list:
        '读已装组合包、安装提供的组合包，及已选却非组合包的名字'
        清单=读取配置清单('dsh',自身.配置档['dir'])
        选中组合包名=list(((清单.get('dsh') or {}).get('profile') or {}).get('bundles') or [])
        依赖=list((清单.get('dependencies') or {}).keys())
        安装文件=open(自身.配置档['installAnchor'],'r',encoding='utf-8')
        try:
            安装清单=json.loads(安装文件.read())
        finally:
            安装文件.close()
        安装依赖=安装清单.get('dependencies') or {}
        组合包名集=list(dict.fromkeys(选中组合包名+依赖+list(安装依赖.keys())))
        组合包表=[]
        记下的依赖=清单.get('dependencies') or {}
        #名字来自已选、依赖和安装供给；逐个读元数据
        for 名称 in 组合包名集:
            已装=名称 in 依赖
            可选=名称 in 可选组合包
            启用=名称 in 选中组合包名
            随附=名称 in 安装依赖
            拥有=已装 and not 随附
            可卸=拥有 or (启用 and not 已装 and not 随附)
            官方=可选
            版本=None
            可得性='missing'
            def 来源(包名:str|None=None,名称:str=名称,记下的规格:str|None=记下的依赖.get(名称) if isinstance(记下的依赖.get(名称),str) else None)->dict:
                '已装且非随附时给出 pnpm 规格'
                if not 拥有 or not isinstance(记下的规格,str):
                    return {}
                return {'source':依赖规格(名称,记下的规格,自身.配置档['dir'],包名)}
            try:
                #读到清单就填版本和声明行；已选却不是组合包也留下
                信息=组合包清单(名称,自身.配置档['dir'],自身.配置档['installAnchor'])
                可得性='installation' if 随附 else 'profile'
                if 信息 is None:
                    if 启用:
                        组合行={'name':名称,'official':官方,'availability':可得性,'enabled':启用,'installed':已装,'optional':可选,'removable':可卸,'error':{'code':'not-bundle'},'rows':[],'overrides':[]}
                        组合行.update(来源())
                        组合包表.append(组合行)
                    continue
                只读='management-required' if 自身.判定保护装载(名称) else None
                版本=读取字符串字段(信息,'version')
                描述=读取字符串字段(信息,'description')
                目录=解析组合包目录('dsh',名称,自身.配置档['installAnchor'],自身.配置档['dir'])
                元=读取插件展示信息(信息.get('name') if isinstance(信息.get('name'),str) else 名称,路径转文件url(os.path.join(目录,'package.json')))
                组合行={'name':名称,'official':官方,'availability':可得性,'enabled':启用,'installed':已装,'optional':可选,'removable':可卸 and 只读 is None}
                if 版本 is not None:
                    组合行['version']=版本
                if 描述 is not None and 描述!='':
                    组合行['description']=描述
                if 元 is not None:
                    组合行['meta']=元
                if 只读 is not None:
                    组合行['readOnlyReason']=只读
                组合行.update(来源(信息.get('name') if isinstance(信息.get('name'),str) else None))
                组合行.update(自身.读取声明行(名称,信息))
                组合包表.append(组合行)
            except Exception as 错误:
                #读失败时，已启用、已装或可选的仍留下错误行
                if 启用 or 已装 or 可选:
                    组合行={'name':名称,'official':官方,'availability':可得性,'enabled':启用,'installed':已装,'optional':可选,'removable':可卸,'error':构造装载错误(错误),'rows':[],'overrides':[]}
                    if 版本 is not None:
                        组合行['version']=版本
                    组合行.update(来源())
                    组合包表.append(组合行)
        return 组合包表

    def 列出注册表(自身)->dict:
        '读本装载询问的注册表：配置首选、回退、以及 pnpm 自己配置命名的那份'
        包管理=自身.配置档.get('packageManager') or {'command':自身.包管理命令}
        查看选项=dict(包管理)
        查看选项['timeoutMs']=自身.检查超时毫秒
        return {
            'registry':自身.注册表配置['registry'],
            'fallbackRegistries':list(自身.注册表配置['fallbackRegistries']),
            'resolved':读取配置档注册表(自身.配置档['dir'],查看选项),
        }

    def 读取声明行(自身,名称:str,信息:dict)->dict:
        '组合包补丁插入的行与其改写的已有行；不可读补丁则抛'
        #没有 bundle 声明就空；否则加载每个补丁文件
        组合包=((信息.get('dsh') or {}).get('bundle'))
        if not isinstance(组合包,dict):
            return {'rows':[],'overrides':[]}
        目录=解析组合包目录('dsh',名称,自身.配置档['installAnchor'],自身.配置档['dir'])
        补丁列表=[]
        for 补丁文件 in 组合包补丁路径(目录,组合包):
            补丁列表.extend(加载覆盖补丁('dsh',补丁文件))
        #活条目记下 id 和解析基址，插入行收成声明
        存活={}
        for 配置 in 自身.ctx.loader.列出插件配置():
            编号=配置.选项.get('id')
            if isinstance(编号,str):
                基址=None
                父=getattr(配置,'parent',None)
                树=getattr(父,'tree',None) if 父 is not None else None
                树上下文=getattr(树,'ctx',None) if 树 is not None else None
                if 树上下文 is not None:
                    基址=getattr(树上下文,'baseUrl',None)
                存活[编号]={'entryId':配置.编号,'baseUrl':基址}
        声明行表=[]
        插件包账=getattr(自身.ctx,'pluginPackages',None)
        回退基址=路径转文件url(os.path.join(目录,'package.json'))
        for 配置行 in 展平配置行(组合条目([[补丁项 for 补丁项 in 补丁列表 if 补丁项.get('insert') is not None]])):
            if not isinstance(配置行.get('id'),str) or not isinstance(配置行.get('name'),str) or 配置行.get('group') is True:
                continue
            声明项={'rowId':配置行['id'],'moduleName':配置行['name']}
            活动=存活.get(配置行['id'])
            if 活动 is not None:
                声明项['entryId']=活动['entryId']
            基址=活动['baseUrl'] if 活动 is not None and 活动.get('baseUrl') else 回退基址
            元=插件包账.元属于(配置行['name'],基址) if 插件包账 is not None and hasattr(插件包账,'元属于') else 读取插件展示信息(配置行['name'],基址)
            if 元 is not None:
                声明项['meta']=元
            声明行表.append(声明项)
        #不是插入、且还没列入的 id，收成覆盖
        声明行标识=set(声明行['rowId'] for 声明行 in 声明行表)
        覆盖=[]
        for 补丁项 in 补丁列表:
            if 'insert' not in 补丁项 and isinstance(补丁项.get('id'),str) and 补丁项['id'] not in 声明行标识:
                if 补丁项['id'] not in 覆盖:
                    覆盖.append(补丁项['id'])
        return {'rows':声明行表,'overrides':覆盖}

    def 读取组合包行(自身,名称:str)->list:
        '组合包补丁展平后的条目选项行'
        信息=组合包清单(名称,自身.配置档['dir'],自身.配置档['installAnchor'])
        if 信息 is None or 'bundle' not in (信息.get('dsh') or {}):
            return []
        目录=解析组合包目录('dsh',名称,自身.配置档['installAnchor'],自身.配置档['dir'])
        补丁=[]
        for 补丁文件 in 组合包补丁路径(目录,信息['dsh']['bundle']):
            补丁.extend(加载覆盖补丁('dsh',补丁文件))
        return 展平配置行(组合条目([补丁]))

    def 判定保护装载(自身,名称:str)->bool:
        '该组合包是否贡献受保护模块或拥有条目'
        for 配置行 in 自身.读取组合包行(名称):
            if 配置行.get('name') in 受保护模块 or (f'include:{配置行.get("id")}')==自身.拥有条目标识:
                return True
        return False

    def 读取磁盘状态(自身)->str:
        '配置档关键文件拼接快照'
        快照文本表=[]
        for 路径 in (
            os.path.join(自身.配置档['dir'],'package.json'),
            配置补丁路径(自身.配置档['dir']),#用户补丁，yml 或同名 json
            os.path.join(自身.配置档['dir'],'pnpm-workspace.yaml'),
            os.path.join(自身.配置档['dir'],'compatibility.json'),
        ):
            try:
                句柄=open(路径,'r',encoding='utf-8')
                try:
                    快照文本表.append(句柄.read())
                finally:
                    句柄.close()
            except FileNotFoundError:
                快照文本表.append('')
        return '\0'.join(快照文本表)
