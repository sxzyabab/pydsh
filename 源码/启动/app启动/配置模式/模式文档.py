'把 Loader 条目/补丁结构与发现的插件输入模式合成一份 JSON Schema 文档'
from __future__ import annotations
from .模式投影 import 创建配置投影器,装载器表达式模式
from ....基础设施.通用工具 import 紧凑json编码

__all__=['构建模式文档']

配置json模式网址='https://json-schema.org/draft/2020-12/schema'
配置模式补丁引用='#/$defs/patchList'

def 引用(名:str)->dict:
    '$defs 引用'
    return {'$ref':'#/$defs/'+名}

def 元数据()->dict:
    '条目元字段模式'
    return {
        'id':{'type':'string','description':'条目 id。条目省略时由 Loader 生成 id；补丁使用已配置的 id。'},
        'name':{'type':'string','description':'插件模块说明符。插入的相对插件路径锚定在其补丁文件旁边。'},
        'config':{},
        'group':{'type':['boolean','null'],'description':'允许对条目列表配置做补丁索引和插入；不选择插件实现。'},
        'disabled':{'anyOf':[{'type':['boolean','null']},引用('loaderExpression')],'description':'布尔值或 !!js 表达式。Loader 会把其他真值当成 disabled；此模式拒绝它们。'},
        'inject':{'anyOf':[{'type':'array','items':{'type':'string'}},{'type':'object'},{'type':'null'}]},
        'intercept':{'type':['object','null']},
        'isolate':{'type':['object','null'],'additionalProperties':{'anyOf':[{'const':True},{'type':'string'}]}},
    }

def 补丁结构()->dict:
    '根树补丁对象'
    return {
        'type':'object',
        'allOf':[引用('entryMetadata')],
        'properties':{'insert':引用('entryList')},
        'description':'insert 追加条目，可选地放进由 id 标识的分组。其他补丁替换给出的字段；config 被整体替换，不是深合并。为真的 name 是断言已有插件名，而不是改名。未知目标，以及没有非空 id 的非 insert 补丁，会被警告并跳过。',
    }

def 构建模式文档(配置档:str,已收集:list,目标表:dict,初始诊断:list)->dict:
    '为组合条目列表与可单独寻址的根树补丁列表建模式'
    #先投影已收集的原生模式，失败记成诊断。
    投影=创建配置投影器()
    诊断=list(初始诊断)
    定义={
        'loaderExpression':装载器表达式模式,
        'entryMetadata':{'type':'object','properties':元数据()},
        'entryList':{'type':'array','items':引用('entry')},
        'patchList':{'type':'array','items':引用('patch')},
        'unknownConfig':{'$comment':'没有可投影的 Config 模式；这是未知配置，不是禁止字段。'},
        'includeConfig':{
            'type':'object','required':['path'],
            'properties':{
                'path':{'type':'string','description':'相对所属 Loader 树解析的 YAML/JSON 文件名。此字段是字面量，不是 !!js 表达式。'},
                'initial':引用('entryList'),
                'patches':{'type':'array','items':引用('includePatch')},
                'enableLogs':{'type':'boolean'},
            },
            'description':'原生 Include 配置保持字面量。仅当文件不存在时使用 initial。被包含的文件有自己的模块解析基址和补丁目标索引。',
        },
        'includePatch':补丁结构(),
    }
    条目=[]
    按条目输出={}
    投影表={}
    树=set(['#/$defs/entryList','#/$defs/includeConfig'])
    必需配置=set(树)
    名表={
        'cordis:group':set(['#/$defs/entryList']),
        'cordis:include':set(['#/$defs/includeConfig']),
    }
    for 收集项 in 已收集:
        输出={键:收集项[键] for 键 in 收集项 if 键!='native'}
        if 收集项.get('tree'):
            输出['configRef']='#/$defs/entryList' if 收集项['tree']=='group' else '#/$defs/includeConfig'
        elif 收集项.get('native') is not None:
            原生=收集项['native']
            投影结果=投影表.get(id(原生))
            if 投影结果 is None:
                定义名=f'config{len(投影表)}'
                try:
                    结果=投影(原生,定义名)
                    定义[定义名]=结果['schema']
                    定义.update(结果['definitions'])
                    投影结果={'reference':'#/$defs/'+定义名,'required':结果['acceptsMissing'] is False,'limitations':结果['limitations']}
                    投影表[id(原生)]=投影结果
                except Exception as 错误:
                    输出['status']='error'
                    诊断.append({'level':'error','path':收集项['path'],'message':str(错误)})
            if 投影结果 is not None:
                输出['configRef']=投影结果['reference']
                输出['status']='partial' if len(投影结果['limitations'])>0 else 'schema'
                if 投影结果['required']:
                    必需配置.add(投影结果['reference'])
                for 消息 in 投影结果['limitations']:
                    诊断.append({'level':'warning','path':收集项['path'],'message':消息})
        if 'configRef' not in 输出:
            输出['configRef']='#/$defs/unknownConfig'
        条目.append(输出)
        按条目输出[id(收集项)]=输出
        if 收集项.get('name') is not None:
            选择=名表.get(收集项['name'])
            if 选择 is None:
                选择=set()
                名表[收集项['name']]=选择
            选择.add(输出['configRef'])
    #同一插件名的多份模式取并集；必需配置在未休眠时才要求 config。
    休眠={'properties':{'disabled':{'anyOf':[{'const':True},引用('loaderExpression')]},'group':{'not':{'const':True}}},'required':['disabled']}
    条目规则=[]
    for 插件名,选择 in 名表.items():
        校验={'properties':{'config':{'anyOf':[{'$ref':引用值} for 引用值 in 选择]}}}
        则=校验
        if all(引用值 in 必需配置 for 引用值 in 选择):
            则={'if':休眠,'else':dict(校验,required=['config'])}
            if not all(引用值 in 树 for 引用值 in 选择):
                则['then']=校验
        条目规则.append({'if':{'properties':{'name':{'const':插件名}},'required':['name']},'then':则})
        if len(选择)>1:
            诊断.append({'level':'warning','message':'插件 '+紧凑json编码(插件名)+' 收集到多份模式；条目校验接受它们的并集，因为模块解析取决于所属树。'})
    定义['entry']={
        'type':'object','required':['name'],'allOf':[引用('entryMetadata')]+条目规则,
        'description':'Loader 条目。未知元数据和插件名会被接受；仅对本配置档收集到的名称提供插件专用校验。同一名称的不同解析使用它们模式的并集。',
    }
    #根补丁按当前 id 指向已收集条目的 config。
    补丁规则=[]
    for 标识,目标 in 目标表.items():
        if 目标.get('name') is None:
            continue
        配置引用=(按条目输出.get(id(目标)) or {}).get('configRef') or '#/$defs/unknownConfig'
        补丁规则.append({
            'if':{
                'required':['id'],'properties':{'id':{'const':标识}},
                'allOf':[
                    {'not':{'required':['insert']}},
                    {'anyOf':[{'not':{'required':['name']}},{'properties':{'name':{'enum':['',目标['name']]}}}]},
                ],
            },
            'then':{'properties':{'config':{'$ref':配置引用}}},
        })
    定义['patch']=dict(补丁结构(),allOf=[引用('entryMetadata')]+补丁规则)
    位置={条目项['path']:下标 for 下标,条目项 in enumerate(条目)}
    诊断.sort(key=lambda 诊断项:位置.get(诊断项.get('path') or '',-1))
    完整=not any(诊断项['level']=='error' for 诊断项 in 诊断) and not any(条目项['status'] in ('partial','unsupported','error') for 条目项 in 条目) and not any(len(选择)>1 for 选择 in 名表.values())
    return {
        '$schema':配置json模式网址,
        'title':f'配置档 {配置档} 的 Cordis 配置',
        'description':'描述 --dump-config 打印的已解析条目列表 YAML。配置档、主目录或 CLI 覆盖层使用 $defs.patchList。用 Cordis 条目列表 YAML 方言解析 !!js。表达式结果、服务依赖、插件启动检查，以及依赖顺序的补丁目标，仍需要运行时校验。',
        '$comment':'组合包、配置档、主目录和 CLI 层按此顺序应用。补丁的 config 会替换整个 config。JSON Schema 的默认值只是注解；除非 required 先拒绝，Schemastery 会在 null 或省略时校验回退值。Schemastery 的联合类型选用第一个成功的分支。根补丁的 id 约束描述的是当前索引，不是更早补丁引入或改掉的 id。include 局部补丁有单独的索引。相对插件插入需要其来源补丁目录；本文档不推断将来的覆盖位置。',
        'type':'array','items':引用('entry'),'$defs':定义,
        'x-cordis':{
            'profile':配置档,
            'complete':完整,
            'entries':条目,
            'diagnostics':诊断,
            'patchSchema':配置模式补丁引用,
        },
    }
