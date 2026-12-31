'把沙箱交来的 parameters 规范化成宿主 ParameterSchemaSpec'
from __future__ import annotations
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import 宿主运行器错误
lazy from .门面_json import (
    模式类型,合法类型文,注解键,json门面工具,
)

__all__=[
    '模式规范化工具',
]

class 模式规范化工具:
    '把沙箱 parameters 收成宿主 ParameterSchemaSpec'

    @staticmethod
    def 规范化必填名(必填名表:object,属性表:dict,路径:str)->set:
        '校验 required 名并做成查找集'
        if 必填名表 is None:
            return set()
        if not json门面工具.是否稠密普通数组(必填名表):
            raise 宿主运行器错误(f'harness.defineTool {路径} 必须是已声明属性名的数组')
        名集=set()
        下标=0
        while 下标<len(必填名表):
            属性名=必填名表[下标]
            if not isinstance(属性名,str):
                raise 宿主运行器错误(f'harness.defineTool {路径} 必须是已声明属性名的数组')
            名集.add(属性名)
            if 属性名 not in 属性表:
                文=紧凑json编码(属性名)
                raise 宿主运行器错误(f'harness.defineTool {路径} 点名了未声明属性 {文}')
            下标+=1
        return 名集

    @staticmethod
    def 规范化属性表(条目:dict,路径:str,必填名:set,原始:bool)->dict:
        '规范化隐式属性表及其后代'
        持有={}
        祖先=set()
        任务列表=[{
            'kind':'map',
            'entries':条目,
            'path':路径,
            'requiredNames':必填名,
            'raw':原始,
            'destination':{'kind':'root','holder':持有},
        }]
        任务=任务列表.pop() if 任务列表 else None
        while 任务 is not None:
            #离开节点时放开祖先
            if 任务['kind']=='leave':
                祖先.discard(id(任务['value']))
                任务=任务列表.pop() if 任务列表 else None
                continue
            #属性表先占位，字段倒序入栈
            if 任务['kind']=='map':
                if id(任务['entries']) in 祖先:
                    raise 宿主运行器错误(f"harness.defineTool {任务['path']} 存在循环")
                json门面工具.断言模式容器键(任务['entries'],任务['path'])
                祖先.add(id(任务['entries']))
                规格={}
                去向=任务['destination']
                if 去向['kind']=='root':
                    去向['holder']['value']=规格
                else:
                    去向['target']['properties']=规格
                任务列表.append({'kind':'leave','value':任务['entries']})
                表项=list(任务['entries'].items())
                下标=len(表项)-1
                while 下标>=0:
                    键,子值=表项[下标]
                    任务列表.append({
                        'kind':'value',
                        'value':子值,
                        'path':f"{任务['path']}.{键}",
                        'forceRequired':键 in 任务['requiredNames'],
                        'raw':任务['raw'],
                        'parameterProperty':True,
                        'destination':{'kind':'property','target':规格,'key':键},
                    })
                    下标-=1
                任务=任务列表.pop() if 任务列表 else None
                continue
            值=任务['value']
            路径=任务['path']
            if not json门面工具.是否普通记录(值):
                raise 宿主运行器错误(f'harness.defineTool {路径} 必须是 ParameterSchemaSpec 属性对象')
            json门面工具.断言模式容器键(值,路径)
            if id(值) in 祖先:
                raise 宿主运行器错误(f'harness.defineTool {路径} 存在循环')
            祖先.add(id(值))
            必填键=('required',) if 任务['parameterProperty'] and not 任务['raw'] else ()
            if 任务['parameterProperty'] and 任务['raw'] and 'required' in 值 and 值.get('type')!='object':
                raise 宿主运行器错误(f'harness.defineTool {路径}.required 属于外层原始 object schema')
            if 任务['parameterProperty'] and not 任务['raw'] and 'required' in 值 and 值['required'] is not True:
                raise 宿主运行器错误(f'harness.defineTool {路径}.required 若出现则必须为 true')
            属性={}
            去向=任务['destination']
            种=去向['kind']
            if 种=='property':
                去向['target'][去向['key']]=属性
            elif 种=='item':
                去向['target']['items']=属性
            else:
                去向['target'][去向['index']]=属性
            任务列表.append({'kind':'leave','value':值})
            if 任务['forceRequired'] or 值.get('required') is True:
                属性['required']=True
            json门面工具.复制注解(值,属性,路径)
            #oneOf 至少两支，倒序入栈
            if 'oneOf' in 值:
                json门面工具.断言模式键(值,路径,('oneOf',)+必填键+注解键)
                if not json门面工具.是否稠密普通数组(值['oneOf']) or len(值['oneOf'])<2:
                    raise 宿主运行器错误(f'harness.defineTool {路径}.oneOf 至少要有两支 schema')
                联合=[]
                属性['oneOf']=联合
                下标=len(值['oneOf'])-1
                while 下标>=0:
                    任务列表.append({
                        'kind':'value',
                        'value':值['oneOf'][下标],
                        'path':f'{路径}.oneOf[{下标}]',
                        'forceRequired':False,
                        'raw':任务['raw'],
                        'parameterProperty':False,
                        'destination':{'kind':'one-of','target':联合,'index':下标},
                    })
                    下标-=1
                任务=任务列表.pop() if 任务列表 else None
                continue
            #原始参数根没写 type 时收成 json
            if 任务['raw'] and 'type' not in 值:
                json门面工具.断言模式键(值,路径,注解键)
                属性['type']='json'
                任务=任务列表.pop() if 任务列表 else None
                continue
            if 值.get('type') not in 模式类型 or (任务['raw'] and 值.get('type')=='json'):
                文=紧凑json编码(值.get('type'))
                raise 宿主运行器错误(f'harness.defineTool {路径} 必须声明合法 type: {合法类型文}（得到 {文}）')
            类型名=值['type']
            属性['type']=类型名
            #嵌套 object 必须显式写出 additionalProperties
            if 类型名=='object':
                允许=('type','properties','additionalProperties')+必填键
                if 任务['raw']:
                    允许=允许+('required',)
                json门面工具.断言模式键(值,路径,允许+注解键)
                if not 任务['raw'] and ('additionalProperties' not in 值 or not isinstance(值['additionalProperties'],bool)):
                    raise 宿主运行器错误(f'harness.defineTool {路径}.additionalProperties 必须显式为 true 或 false')
                if 任务['raw'] and 'additionalProperties' in 值 and not isinstance(值['additionalProperties'],bool):
                    raise 宿主运行器错误(f'harness.defineTool {路径}.additionalProperties 必须是布尔')
                if 任务['raw'] and 'required' in 值 and 值['required'] is None:
                    raise 宿主运行器错误(f'harness.defineTool {路径}.required 必须是已声明属性名的数组')
                if 任务['raw']:
                    属性['additionalProperties']=值['additionalProperties'] if 'additionalProperties' in 值 else True
                else:
                    属性['additionalProperties']=值['additionalProperties']
                if 'properties' in 值:
                    属性表=值['properties']
                    if not json门面工具.是否普通记录(属性表):
                        raise 宿主运行器错误(f'harness.defineTool {路径}.properties 必须是 schema 对象表')
                    if 任务['raw']:
                        嵌套必填=模式规范化工具.规范化必填名(值.get('required'),属性表,f'{路径}.required')
                    else:
                        嵌套必填=set()
                    任务列表.append({
                        'kind':'map',
                        'entries':属性表,
                        'path':f'{路径}.properties',
                        'requiredNames':嵌套必填,
                        'raw':任务['raw'],
                        'destination':{'kind':'properties','target':属性},
                    })
                elif 任务['raw'] and 值.get('required') is not None:
                    模式规范化工具.规范化必填名(值['required'],{},f'{路径}.required')
            elif 类型名=='array':
                json门面工具.断言模式键(值,路径,('type','items')+必填键+注解键)
                if 'items' in 值:
                    任务列表.append({
                        'kind':'value',
                        'value':值['items'],
                        'path':f'{路径}.items',
                        'forceRequired':False,
                        'raw':任务['raw'],
                        'parameterProperty':False,
                        'destination':{'kind':'item','target':属性},
                    })
            elif 类型名 in ('string','number','integer','boolean','null'):
                json门面工具.断言模式键(值,路径,('type','enum','const')+必填键+注解键)
                if 'enum' in 值:
                    if not json门面工具.是否稠密普通数组(值['enum']) or len(值['enum'])==0:
                        raise 宿主运行器错误(f'harness.defineTool {路径}.enum 必须是非空数组')
                    属性['enum']=json门面工具.克隆json(值['enum'],f'harness.defineTool {路径}.enum')
                if 'const' in 值:
                    属性['const']=json门面工具.克隆json(值['const'],f'harness.defineTool {路径}.const')
            elif 类型名=='json':
                json门面工具.断言模式键(值,路径,('type',)+必填键+注解键)
            else:
                raise 宿主运行器错误(f'harness.defineTool {路径} 必须声明合法 type: {合法类型文}')
            任务=任务列表.pop() if 任务列表 else None
        return 持有['value'] if 'value' in 持有 else {}

    @staticmethod
    def 规范化参数模式规格(参数模式:object,路径:str='parameters')->dict:
        '把沙箱 parameters 收成宿主 ParameterSchemaSpec'
        if not json门面工具.是否普通记录(参数模式):
            raise 宿主运行器错误(f'harness.defineTool {路径} 必须是 ParameterSchemaSpec 对象')
        if 参数模式.get('type')=='object':
            json门面工具.断言模式键(参数模式,路径,('type','properties','required','additionalProperties')+注解键)
            if not json门面工具.是否普通记录(参数模式.get('properties')):
                raise 宿主运行器错误(f'harness.defineTool {路径}.properties 必须是 schema 对象表')
            if 'additionalProperties' in 参数模式 and 参数模式['additionalProperties'] is not True:
                raise 宿主运行器错误(f'harness.defineTool {路径}.additionalProperties 必须为 true 或省略，因为隐式参数根是开放的')
            if 'required' in 参数模式 and 参数模式['required'] is None:
                raise 宿主运行器错误(f'harness.defineTool {路径}.required 必须是已声明属性名的数组')
            必填=模式规范化工具.规范化必填名(参数模式.get('required'),参数模式['properties'],f'{路径}.required')
            根注解={}
            json门面工具.复制注解(参数模式,根注解,路径)
            规格结果={'spec':模式规范化工具.规范化属性表(参数模式['properties'],路径,必填,True)}
            if len(根注解)>0:
                规格结果['rootAnnotations']=根注解
            return 规格结果
        return {'spec':模式规范化工具.规范化属性表(参数模式,路径,set(),False)}
