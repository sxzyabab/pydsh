'按调用方给的模式库惰性组装生成的远程定义。不登记、不传输'
from __future__ import annotations
__all__=['远程信息','远程信息工具']

class 远程信息工具:
    '对生成出来的调用描述符做判定与副本修补。描述符是线协议载荷，键名原样'
    @staticmethod
    def 是否远程方法(描述符:object)->bool:
        '直接调用、严格结果，并且带 input 与 invoke，才是生成出来的直接方法'
        if not isinstance(描述符,dict):
            return False
        调用=描述符.get('invocation')
        结果=描述符.get('result')
        if not isinstance(调用,dict) or 调用.get('kind')!='direct':
            return False
        if not isinstance(结果,dict) or 结果.get('mode')!='strict':
            return False
        return callable(描述符.get('input')) and callable(描述符.get('invoke'))

    @staticmethod
    def 补齐参数(参数:dict)->dict:
        '生成器可以省略 wire，省略时线路名就是源参数名'
        副本=dict(参数)
        if 副本.get('wire') is None:
            副本['wire']=副本['name']
        return 副本

    @staticmethod
    def 带说明的结果(结果:dict)->dict:
        '有说明且已有 JSON Schema 时，把说明写进模式副本。结果始终是字典'
        if 结果.get('description') is None or 结果.get('jsonSchema') is None:
            return 结果
        模式=dict(结果['jsonSchema'])
        模式['description']=结果['description']
        副本=dict(结果)
        副本['jsonSchema']=模式
        return 副本

    @staticmethod
    def 是可选(参数:dict)->bool:
        'json 来源且接受缺席时，线路字段可以不出现'
        if 参数.get('source')!='json':
            return False
        return 参数.get('acceptsUndefined') is True

class 具名输入:
    '按线路名组装的对象模式。create 与 json 投影都只建一次'
    def __init__(自身,参数列表:list,严格:bool,模式库:object):
        '保存参数、是否严格，以及调用方的模式库'
        自身._参数列表=参数列表
        自身._严格=严格
        自身._模式库=模式库
        自身._模式=None
        自身._投影=None

    def _编解码(自身,参数:dict)->dict:
        '严格时用 strictCodec，否则用 codec。二者都是带 create 的字典'
        if 自身._严格:
            return 参数['strictCodec']
        return 参数['codec']

    def create(自身)->object:
        '建严格对象模式。可选线路字段用 optional，其余用 nonoptional'
        if 自身._模式 is None:
            字段={}
            for 参数 in 自身._参数列表:
                值=自身._编解码(参数)['create']()
                if 远程信息工具.是可选(参数):
                    字段[参数['wire']]=值.optional()
                else:
                    字段[参数['wire']]=值.nonoptional()
            自身._模式=自身._模式库.strictObject(字段)
        return 自身._模式

    @property
    def jsonSchema(自身)->object:
        '投影出的 JSON Schema。表达不了时没有这份字段'
        return 自身._投影结果().get('jsonSchema')

    @property
    def jsonSchemaError(自身)->object:
        '表达不了时的说明'
        return 自身._投影结果().get('jsonSchemaError')

    def _投影结果(自身)->dict:
        '有任一参数给不出 JSON Schema 时只留下错误'
        if 自身._投影 is not None:
            return 自身._投影
        #有参数给不出模式时，整份投影只留这条错误
        for 参数 in 自身._参数列表:
            编解码=自身._编解码(参数)
            if 编解码.get('jsonSchema') is None:
                错误=编解码.get('jsonSchemaError')
                if 错误 is None:
                    错误=f'参数 {参数["wire"]} 没有 JSON Schema'
                自身._投影={'jsonSchemaError':错误}
                return 自身._投影
        #都能表达时，按线路名拼一份对象模式
        属性表={}
        必需=[]
        for 参数 in 自身._参数列表:
            编解码=自身._编解码(参数)
            模式=dict(编解码['jsonSchema'])
            if 参数.get('description') is not None:
                模式['description']=参数['description']
            属性表[参数['wire']]=模式
            if not 远程信息工具.是可选(参数):
                必需.append(参数['wire'])
        自身._投影={
            'jsonSchema':{
                'type':'object',
                'properties':属性表,
                'required':必需,
                'additionalProperties':False,
            },
        }
        return 自身._投影

class 直接方法:
    '一个直接端点的具名输入与线路转发。输入模式与投影到用时才建'
    def __init__(自身,参数列表:list,命名空间:str,方法名:str,定义:dict,模式库:object):
        '收下端点事实。转发按线路名取值，命名空间访问仍走网关挂载'
        自身._参数列表=参数列表
        自身._命名空间=命名空间
        自身._方法名=方法名
        自身._定义=定义
        自身._模式库=模式库
        自身._输入=[None,None]

    def 取输入(自身,选项:dict|None=None)->具名输入:
        'strict 与非 strict 各缓存一份具名输入'
        严格=isinstance(选项,dict) and 选项.get('strict') is True
        下标=1 if 严格 else 0
        if 自身._输入[下标] is None:
            自身._输入[下标]=具名输入(自身._参数列表,严格,自身._模式库)
        return 自身._输入[下标]

    def 调用(自身,远程:object,输入:dict,信号:object=None)->object:
        '按线路名取参数。声明了取消时信号排在业务参数之后'
        值列表=[]
        for 参数 in 自身._参数列表:
            线路名=参数['wire']
            值列表.append(输入[线路名] if 线路名 in 输入 else None)
        if 自身._定义.get('cancellation') is not None:
            值列表.append(信号)
        接收者=getattr(远程,自身._命名空间)
        方法=getattr(接收者,自身._方法名)
        return 方法(*值列表)

class 远程信息:
    '调用方给的规格与模式库。描述符和方法索引在第一次访问时建好后复用'
    def __init__(自身,规格:dict,模式库:object):
        '只保存规格和模式库，不在构造时建解析器'
        自身._规格=规格
        自身._模式库=模式库
        自身._索引=None

    @classmethod
    def 创建(类,规格:dict,模式库:object)->远程信息:
        '留下每个端点的一份生成定义。第一次访问才建描述符和方法索引'
        return 类(规格,模式库)

    @property
    def package(自身)->str:
        '包名。制品字段，与贡献字典的 package 同一键'
        return 自身._规格['package']

    @property
    def descriptors(自身)->list:
        '全部调用描述符'
        return 自身._解析()['descriptors']

    @property
    def methods(自身)->dict:
        '直接方法，键是端点'
        return 自身._解析()['methods']

    def _解析(自身)->dict:
        '建描述符列表和直接方法表。直接方法才挂 input 与 invoke'
        if 自身._索引 is not None:
            return 自身._索引
        描述符列表=[]
        方法表={}
        for 端点,定义 in 自身._规格['methods'].items():
            分隔=端点.find('/')
            命名空间=端点[:分隔]
            方法名=端点[分隔+1:]
            参数列表=[远程信息工具.补齐参数(参数) for 参数 in 定义['parameters']]
            描述符=dict(定义)
            描述符['id']=自身._规格['package']+'#'+端点
            描述符['namespace']=命名空间
            描述符['method']=方法名
            描述符['parameters']=参数列表
            描述符['result']=远程信息工具.带说明的结果(定义['result'])
            if 定义['invocation']['kind']=='direct':
                装配=直接方法(参数列表,命名空间,方法名,定义,自身._模式库)
                描述符['input']=装配.取输入
                描述符['invoke']=装配.调用
                方法表[端点]=描述符
            描述符列表.append(描述符)
        自身._索引={'descriptors':描述符列表,'methods':方法表}
        return 自身._索引

