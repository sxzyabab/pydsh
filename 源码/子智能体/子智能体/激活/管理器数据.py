'子智能体管理器的数据形态、门闩与读取工具'
import threading
from dataclasses import dataclass as 数据类

__all__=[
    '激活宿主','本地创建','物化输入','物化中','关闭范围','驻留激活','关闭票',
    '失败消息','新门闩','写入门闩','读下','等到任一','会话序号','头取',
]

@数据类
class 激活宿主:
    '运行时交给管理器的三个回调'
    启动外部:object
    准备可续运行:object
    观察激活:object

@数据类
class 本地创建:
    '全新子会话才有。冷恢复没有这份'
    工作目录:object
    种子:object
    元数据:object
    继承事件数:int
    委托策略:object
    描述符:object

@数据类
class 物化输入:
    '一次物化的固定字段。规格和请求仍是包外字典'
    种类:str
    子标识:str
    父智能体:object
    提供方:str
    投递:str=None
    创建:object=None
    智能体选项:object=None
    组合:object=None
    输出模式:object=None
    启动:object=None

@数据类
class 物化中:
    '正在物化的一条。谱系是 id，用来判断该不该拆'
    谱系:frozenset
    落定:dict

@数据类
class 关闭范围:
    '一次排空根和它当时保留的成员 id'
    根激活:object
    成员:set

@数据类
class 驻留激活:
    '一条已发布或正在发布的激活。回执才把 childId、result、dispose 组回字典'
    激活池:object
    释放槽:object
    子标识:str
    父智能体:object
    投递:str
    结果门:dict
    种类:str
    谱系:frozenset
    观察者:object
    关闭中:object=None
    拥有的子:set=None
    已宣布:bool=False
    运行句柄:object=None
    句柄:object=None
    输出起点:object=None
    结构化:object=None
    失败于:object=None
    刷新门闩:object=None

@数据类
class 关闭票:
    '维护决定交回的关闭门闩。门闩本身仍是跨包可变字典'
    门闩:dict

def 失败消息(错误):
    '只取执行或拆除失败的外层文案'
    if isinstance(错误,BaseException):
        return str(错误)
    return 'unknown teardown failure'

def 新门闩():
    '别的线程写完后 set。不是可链式结算的对象'
    return {'完成':threading.Event(),'值':None,'错误':None}

def 写入门闩(门闩,值=None,错误=None):
    '工作线程写好结果后放开等待方'
    if 错误 is not None:
        门闩['错误']=错误
    else:
        门闩['值']=值
    门闩['完成'].set()

def 读下(门闩):
    '调用方等到结果。失败则抛出'
    门闩['完成'].wait()
    if 门闩['错误'] is not None:
        错误=门闩['错误']
        if isinstance(错误,BaseException):
            raise 错误
        raise RuntimeError(str(错误))
    return 门闩['值']

def 等到任一(门闩列表):
    '任一门闩放开就返回。空列表立刻返回'
    if len(门闩列表)==0:
        return
    汇合=threading.Event()
    def 盯(门闩):
        '这一门放开后汇合'
        门闩['完成'].wait()
        汇合.set()
    for 门闩 in 门闩列表:
        threading.Thread(target=盯,args=(门闩,),daemon=True).start()
    汇合.wait()

def 会话序号(会话):
    '下一序号'
    return 会话.seq

def 头取(头,字段名):
    '会话头字段；缺席为 None'
    return 头[字段名] if 字段名 in 头 else None#头是映射
