'按所有者记下文件在或不在。写和编辑按这次记录决定能不能动'
from dataclasses import dataclass
from ..文件系统 import 尚未观察,路径不存在

__all__=['存在观察','缺失观察','观察态门','文件系统观察策略插件']

@dataclass(frozen=True)
class 存在观察:
    '这个目标当时在，版本是看到的那一版'
    版本:object

@dataclass(frozen=True)
class 缺失观察:
    '这个目标当时不在'

def 取所有者(行动者):
    '''从工具执行取会话标识，拿不到给 None。
    跨包只有对象这一种形状，所以按属性读。'''
    if 行动者 is None:
        return None
    智能体=getattr(行动者,'智能体',None)
    if 智能体 is None:
        return None
    会话=getattr(智能体,'session',None)
    if 会话 is None:
        return None
    return 会话.id

class 观察态门:
    '一个上下文里的观察，按所有者记下目标在或不在。'
    def __init__(自身):
        '所有者标识到目标键到观察。会话拆除时清掉对应条目'
        自身.观察簿={}

    def _先前(自身,目标,行动者):
        '取这个所有者在这个目标上记下的上一次观察；没有给 None'
        所有者标识=取所有者(行动者)
        if 所有者标识 is None:
            return None
        目标表=自身.观察簿.get(所有者标识)
        if 目标表 is None:
            return None
        return 目标表.get(目标['targetKey'])

    def 写意图(自身,目标,行动者):
        '见过且当时在：按那个版本替换。没见过或当时不在：只允许新建'
        先前=自身._先前(目标,行动者)
        if isinstance(先前,存在观察):
            return {'kind':'replaceIfVersion','version':先前.版本}
        return {'kind':'createIfAbsent'}

    def 编辑意图(自身,目标,行动者):
        '没见过拒绝。当时不在拒绝。当时在则用那个版本做比较'
        展示路径=目标['displayPath']
        先前=自身._先前(目标,行动者)
        if 先前 is None:
            raise 尚未观察(f'编辑「{展示路径}」之前必须先读取')
        if isinstance(先前,缺失观察):
            raise 路径不存在(f'不能编辑「{展示路径}」：文件不存在')
        return {'version':先前.版本}

    def 观察(自身,目标,观察载荷,行动者):
        '有所有者时记下这一次在或不在。kind、version 只在这里读'
        所有者标识=取所有者(行动者)
        if 所有者标识 is None:
            return
        if 观察载荷['kind']=='present':
            记录=存在观察(观察载荷['version'])
        else:
            记录=缺失观察()
        目标表=自身.观察簿.get(所有者标识)
        if 目标表 is None:
            目标表={}
            自身.观察簿[所有者标识]=目标表
        目标表[目标['targetKey']]=记录

class 文件系统观察策略插件:
    '挂上三个 fs 意图事件；拆掉时丢掉全部观察。'
    依赖=[]

    def __init__(自身,上下文):
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        观察门=观察态门()
        def 拆除工厂():
            '拆掉时清空观察簿'
            def 清理():
                观察门.观察簿.clear()
            return 清理
        上下文.副作用(拆除工厂,'fs-observation-policy observed-state teardown')
        def 写意图监听(目标,行动者,*其余):
            '占用写意图这一槽，不把决策交给下一个监听器'
            return 观察门.写意图(目标,行动者)
        上下文.监听('fs/write-intent',写意图监听)
        def 编辑意图监听(目标,行动者,*其余):
            '占用编辑意图这一槽'
            return 观察门.编辑意图(目标,行动者)
        上下文.监听('fs/edit-intent',编辑意图监听)
        def 观察监听(目标,观察载荷,行动者,*其余):
            '同步记下观察。成功的变更已经提交，这里不再抛错'
            观察门.观察(目标,观察载荷,行动者)
        上下文.监听('fs/observed',观察监听)
        def 会话拆除(派发对象,会话):
            '会话拆除后丢掉它的观察'
            观察门.观察簿.pop(会话.id,None)
        上下文.监听('session/disposed',会话拆除)

default=文件系统观察策略插件
