'投影原生 Config 输入约束，不执行其校验器或变换回调'
from __future__ import annotations
from collections.abc import Callable as 可调用
import math
from ..异常 import 启动错误
from .模式识别 import (
    装载器表达式模式,是否原生模式,可移植源,创建模式检查,
)
from .模式工具 import (
    偶发键,继承名,json值,常量,re_escape,可空,表达式化,校验易变放置,取值,带元,
)
from .模式浅校验 import 浅校验

__all__=['装载器表达式模式','创建配置投影器','是否原生模式','创建模式检查']

def 创建配置投影器()->可调用:
    '返回把一份受信任原生 Config 图投影进外围文档定义的函数'
    可移植模式=创建模式检查()
    构建结果={}
    def 投影(根:object,前缀:str)->dict:
        '投影一棵图'
        校验易变放置(根,'config')
        完成={}
        严格节点={}
        活动=set()
        递归名={}
        定义={}
        限制=[]
        元效果=[]
        def 记限制(路径:str,消息:str)->str:
            '记下限制文案'
            文本=路径+': '+消息
            限制.append(文本)
            return 文本
        def 访问(节点:object,路径:str,严格:bool=False)->dict:
            '访问一个原生节点'
            键=id(节点)
            if 严格:
                if 键 not in 严格节点:
                    严格节点[键]=节点
                键=('s',id(严格节点[键]))
            else:
                键=('n',id(节点))
            if 键 in 完成:
                return 完成[键]
            if 键 in 活动:
                定义名=递归名.get(键)
                if 定义名 is None:
                    定义名=f'{前缀}Recursive{len(递归名)}'
                    递归名[键]=定义名
                元=取值(节点,'meta') or {}
                类型=取值(节点,'type')
                return {
                    'schema':{'$ref':'#/$defs/'+定义名},
                    'acceptsMissing':False if 类型!='lazy' and 元.get('required') else 'unknown',
                    'exact':True,'recursive':True,'effectful':True,'mutating':True,
                }
            活动.add(键)
            类型=取值(节点,'type')
            元=dict(取值(节点,'meta') or {})
            #惰性节点先展开到具体模式再投影；volatile 只记在结果上。
            if 类型=='lazy':
                内部=节点
                元值=dict(取值(节点,'meta') or {})
                if 元值.get('volatile'):
                    元值=dict(元值)
                    元值['volatile']=False
                链=set()
                松投影=None
                while 取值(内部,'type')=='lazy':
                    缓存内部=是否原生模式(取值(内部,'inner'))
                    if 元值.get('loose'):
                        消息=记限制(路径,'惰性宽松回退可能接受其内部模式会拒绝的输入')
                        if not 缓存内部:
                            元效果.append(记限制(路径,'未解析的宽松惰性元数据传播可能影响共享模式'))
                        松投影={
                            'schema':{'x-cordis':{'loose':True,'limitations':[消息]}},
                            'acceptsMissing':True,'exact':False,'recursive':False,'effectful':True,'mutating':False,
                        }
                        break
                    身份=id(内部)
                    if 身份 in 链:
                        raise 启动错误(路径+'：惰性循环没有具体模式')
                    链.add(身份)
                    下一=取值(内部,'inner') if 缓存内部 else 构建结果.get(id(内部))
                    构建器=取值(内部,'builder')
                    if 下一 is None and callable(构建器):
                        下一=构建器()
                        构建结果[id(内部)]=下一
                    if not 是否原生模式(下一):
                        raise 启动错误(路径+'：惰性模式没有原生构建结果，也没有已解析的内部模式')
                    下一元=取值(下一,'meta') or {}
                    if not 缓存内部:
                        for 字段 in ('required','default','min','max','step','pattern','loose','volatile'):
                            if 字段 in 元值 and 字段 not in 下一元:
                                真值=bool(元值.get(字段)) if 字段 in ('required','loose','volatile') else 元值.get(字段) is not None
                                if 真值:
                                    元效果.append(记限制(路径,'惰性元数据传播可能影响共享模式；校验需要原生执行'))
                                    break
                    元值=下一元 if 缓存内部 else dict(元值,**下一元)
                    合并=dict(下一.__dict__) if hasattr(下一,'__dict__') else dict(下一)
                    合并['meta']=元值
                    校验易变放置(合并,路径+'/lazy',True)
                    内部=下一
                投影结果=松投影 if 松投影 is not None else 访问(内部 if 取值(内部,'meta')==元值 else 带元(内部,元值),路径+'/lazy',严格)
                if (取值(节点,'meta') or {}).get('volatile'):
                    模式=dict(投影结果['schema'])
                    扩展=dict(模式.get('x-cordis') or {})
                    扩展['volatile']=True
                    模式['x-cordis']=扩展
                    投影结果=dict(投影结果,schema=模式)
            else:
                #其余类型先收子节点，再按 type 投影；投影不了的约束只记限制。
                自有限制=[]
                输入限制=[]
                不支持=False
                def 输入限制消息(消息:str):
                    '记下输入限制'
                    输入限制.append(消息)
                    自有限制.append(记限制(路径,消息))
                def 注解(值:object,名:str)->dict:
                    'JSON 兼容注解'
                    try:
                        return {'ok':True,'value':json值(值)}
                    except Exception as 错误:
                        自有限制.append(记限制(f'{路径}/{名}',f'注解被省略: {错误}'))
                        return {'ok':False}
                子结果=[]
                def 子(值:object,后缀:str,子严格:bool=False)->dict:
                    '访问子节点'
                    if 值 is None:
                        raise 启动错误(f'{路径}: {类型} schema 缺少 {后缀}')
                    结果=访问(值,路径+'/'+后缀,子严格)
                    子结果.append(结果)
                    return 结果
                for 字段 in ('min','max','step'):
                    if 元.get(字段) is None or math.isfinite(元[字段]):
                        continue
                    惰性=元[字段]==float('inf') if 字段=='max' else (字段=='min' and 元['min']==float('-inf') and not 元.get('step'))
                    if not 惰性:
                        输入限制消息('省略了非有限的 '+字段+' 约束；需要原生校验')
                    元.pop(字段,None)
                核心=True
                字典校验=None
                if 类型=='any':
                    核心=True
                elif 类型=='never':
                    核心=False
                elif 类型=='const':
                    try:
                        def 对象比较():
                            '对象常量比较限制'
                            输入限制消息('对象常量的继承成员比较需要原生校验')
                        核心=False if 取值(节点,'value') is None else 常量(json值(取值(节点,'value'),True),对象比较)
                    except Exception as 错误:
                        核心=True
                        输入限制消息(f'常量约束需要原生校验：{错误}')
                elif 类型=='boolean':
                    核心={'type':'boolean'}
                elif 类型=='string':
                    核心={'type':'string'}
                    if 元.get('min') is not None:
                        if 元['min']<=1:
                            核心['minLength']=max(0,int(math.ceil(元['min'])))
                        else:
                            输入限制消息('UTF-16 最小长度需要原生校验')
                    if 元.get('max') is not None:
                        if 元['max']<0:
                            核心=False
                        else:
                            上限=int(math.floor(元['max']))
                            核心['maxLength']=上限
                            if 上限>0:
                                输入限制消息('UTF-16 最大长度需要原生校验')
                    模式元=元.get('pattern')
                    if 模式元 and 核心 is not False:
                        源=模式元['source'] if isinstance(模式元,dict) else getattr(模式元,'source',None)
                        标志=模式元.get('flags') if isinstance(模式元,dict) else getattr(模式元,'flags',None)
                        if 可移植模式(源 or '',标志 or ''):
                            核心['pattern']=源
                        else:
                            输入限制消息('正则语法或 Unicode 语义需要原生校验')
                elif 类型=='number':
                    核心={'type':'number'}
                    if 元.get('min') is not None:
                        核心['minimum']=元['min']
                    if 元.get('max') is not None:
                        核心['maximum']=元['max']
                    if 元.get('step'):
                        步=abs(元['step'])
                        原点=元['min'] if 元.get('min') is not None else 0
                        if 步!=int(步) or (原点%步)!=0:
                            输入限制消息('分数或带偏移的数值步长需要原生校验')
                        elif 步==1:
                            核心['type']='integer'
                        else:
                            核心['multipleOf']=步
                elif 类型=='object':
                    字典=取值(节点,'dict') or {}
                    必需=[]
                    属性={}
                    for 键,字段值 in 字典.items():
                        值=子(字段值,键)
                        if 值['acceptsMissing'] is False:
                            必需.append(键)
                        属性[键]=值['schema']
                    核心={'type':'object','properties':属性}
                    if len(必需)>0:
                        核心['required']=必需
                elif 类型=='array':
                    数组项=子(取值(节点,'inner'),'items')
                    核心={'type':'array','items':数组项['schema']}
                    内部=取值(节点,'inner')
                    内部元=取值(内部,'meta') or {} if 内部 is not None else {}
                    if 元.get('min') is not None and 内部元.get('default') is None:
                        核心['minItems']=max(0,int(math.ceil(元['min'])))
                    if 元.get('max') is not None:
                        if 元['max']<0:
                            核心=False
                        else:
                            核心['maxItems']=int(math.floor(元['max']))
                elif 类型=='dict':
                    值模式=子(取值(节点,'inner'),'values')['schema']
                    核心={'type':'object','additionalProperties':值模式}
                    键节点=取值(节点,'sKey')
                    if 键节点 is not None:
                        键=子(键节点,'keys')
                        键元=取值(键节点,'meta') or {}
                        全串=取值(键节点,'type')=='string' and 键元.get('min') is None and 键元.get('max') is None and 键元.get('pattern') is None
                        if not 全串 and (严格 or 键['effectful']):
                            字典校验={'keySchema':键['schema'],'valueSchema':值模式}
                            核心={'type':'object'}
                            输入限制消息('字典键归一化可能覆盖未校验的值；需要原生校验' if 键['effectful'] else '严格的字典过滤和值校验需要原生校验')
                        else:
                            核心['propertyNames']=键['schema']
                elif 类型=='tuple':
                    列表=取值(节点,'list')
                    if 列表 is None:
                        raise 启动错误(路径+'：元组模式缺少其列表')
                    值表=[子(元组项,str(下标)) for 下标,元组项 in enumerate(列表)]
                    核心={'type':'array'}
                    if len(值表)>0:
                        核心['prefixItems']=[模式项['schema'] for 模式项 in 值表]
                    最小=0
                    for 下标,值 in enumerate(值表):
                        if 值['acceptsMissing'] is False:
                            最小=下标+1
                    if 最小:
                        核心['minItems']=最小
                elif 类型=='union':
                    列表=取值(节点,'list')
                    if 列表 is None:
                        raise 启动错误(路径+'：联合模式缺少其列表')
                    变体=[子(变体项,str(下标),严格) for 下标,变体项 in enumerate(列表)]
                    if any(变体项['mutating'] for 变体项 in 变体[:-1]):
                        核心=True
                        输入限制消息('更早的联合分支可能改变后续校验输入；需要原生校验')
                    else:
                        核心={'anyOf':[变体项['schema'] for 变体项 in 变体]} if len(变体)>0 else False
                elif 类型=='transform':
                    核心=子(取值(节点,'inner'),'input',True)['schema']
                    输入限制消息('变换回调的校验和归一化既不执行也不投影')
                else:
                    核心=True
                    不支持=True
                    输入限制消息(f'原生模式类型 {类型} 没有静态投影')
                #loose 放宽精确性；默认值能静态核对时才决定可否省略。
                if 元.get('loose'):
                    核心=True
                    输入限制消息('宽松校验可能用默认值替换非法值')
                递归=any(值['recursive'] for 值 in 子结果)
                容器=类型 in ('object','array','dict','tuple')
                变异=不支持 or any(值['mutating'] or (容器 and 值['effectful']) for 值 in 子结果)
                精确=len(输入限制)==0 and all(值['exact'] for 值 in 子结果)
                回退=None if 元.get('default') is None and 'default' not in 元 else 注解(元.get('default'),'default')
                if 元.get('required'):
                    接受缺席=False
                elif 不支持:
                    接受缺席='unknown'
                elif 元.get('default') is None:
                    接受缺席=True
                elif not (回退 and 回退.get('ok')):
                    接受缺席='unknown'
                elif 递归:
                    接受缺席='unknown'
                    输入限制消息('递归默认值校验无法静态判定')
                elif not 精确:
                    接受缺席='unknown'
                else:
                    接受缺席=浅校验(核心,回退['value'])
                注解表={}
                if 回退 and 回退.get('ok'):
                    注解表['default']=回退['value']
                原生={}
                描述=元.get('description')
                if isinstance(描述,str):
                    注解表['description']=描述
                elif 描述:
                    描述注=注解(描述,'description')
                    if 描述注.get('ok'):
                        原生['descriptions']=描述注['value']
                        英文=描述.get('en') if isinstance(描述,dict) else None
                        if 英文 is None and isinstance(描述,dict):
                            英文=描述.get('') or (next(iter(描述.values())) if len(描述)>0 else None)
                        if isinstance(英文,str):
                            注解表['description']=英文
                if 字典校验 is not None:
                    原生['dictionaryValidation']=字典校验
                def 拷贝(名:str,值:object):
                    '拷贝注解'
                    if 值 is None:
                        return
                    结果=注解(值,名)
                    if 结果.get('ok'):
                        原生[名]=结果['value']
                for 字段 in ('role','extra','hidden','disabled','collapse','link','comment','badges','loose','volatile'):
                    拷贝(字段,元.get(字段))
                模式元=元.get('pattern')
                if 模式元:
                    标志=模式元.get('flags') if isinstance(模式元,dict) else getattr(模式元,'flags',None)
                    if 标志:
                        拷贝('patternFlags',标志)
                if 类型=='union':
                    原生['branchSelection']='first-success'
                if 接受缺席=='unknown':
                    原生['omissionValidation']='runtime'
                if len(自有限制)>0:
                    原生['type']=类型
                    for 字段 in ('min','max','step','pattern'):
                        拷贝(字段,元.get(字段))
                    原生['limitations']=自有限制
                if len(原生)>0:
                    注解表['x-cordis']=原生
                输入=可空(核心,接受缺席 is not False)
                if isinstance(输入,bool):
                    输入模式={} if 输入 else {'not':{}}
                else:
                    输入模式=输入
                投影结果={
                    'schema':dict(输入模式,**注解表),
                    'acceptsMissing':接受缺席,
                    'exact':精确 and 接受缺席!='unknown',
                    'recursive':递归,
                    'effectful':不支持 or 类型=='transform' or bool(元.get('loose')) or any(子项['effectful'] for 子项 in 子结果),
                    'mutating':变异,
                }
            活动.discard(键)
            定义名=递归名.get(键)
            if 定义名 is not None:
                定义[定义名]=投影结果['schema']
                投影结果=dict(投影结果,schema={'$ref':'#/$defs/'+定义名})
            完成[键]=投影结果
            return 投影结果
        结果=访问(根,'config')
        模式=表达式化(结果['schema'])
        return {
            'schema':{'anyOf':[模式,{}]} if len(元效果)>0 else 模式,
            'definitions':{键:表达式化(值,False) for 键,值 in 定义.items()},
            'acceptsMissing':'unknown' if len(元效果)>0 else 结果['acceptsMissing'],
            'limitations':list(dict.fromkeys(限制)),
        }
    return 投影
