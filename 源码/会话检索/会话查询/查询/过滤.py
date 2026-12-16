'与提供方无关的逻辑会话与事件文本纯谓词'
import re
from ..异常 import 会话查询过滤非法

空白切分=re.compile(r'\s+',re.ASCII)

def 过滤会话结果(记录列表,过滤器列表=None):
    '套用与运算的逻辑会话过滤器，并保持输入顺序'
    子句列表=[] if 过滤器列表 is None else 过滤器列表
    谓词列表=[会话谓词(子句) for 子句 in 子句列表]
    结果=[]
    for 记录 in 记录列表:
        if all(谓词(记录) for 谓词 in 谓词列表):
            结果.append(记录)
    return 结果

def 过滤会话事件文档(文档列表,过滤器列表=None):
    '对语义文档套用与运算的事件过滤器'
    子句列表=[] if 过滤器列表 is None else 过滤器列表
    谓词列表=[事件谓词(子句) for 子句 in 子句列表]
    结果=[]
    for 文档 in 文档列表:
        if all(谓词(文档) for 谓词 in 谓词列表):
            结果.append(文档)
    return 结果

def 物化会话结果过滤器(过滤器列表):
    '在跨过异步边界之前复制并校验逻辑会话过滤器'
    校验数组(过滤器列表)
    副本=[]
    for 子句 in 过滤器列表:
        种类=子句['kind']
        if 种类=='id':
            副本.append({'kind':'id','values':复制字符串列表('id',子句['values'])})
        elif 种类=='cwd':
            副本.append({'kind':'cwd','values':复制可空字符串列表('cwd',子句['values'])})
        elif 种类=='created-at':
            副本.append(复制区间('created-at',子句))
        elif 种类=='parent':
            副本.append({'kind':'parent','values':复制可空字符串列表('parent',子句['values'])})
        elif 种类=='availability':
            可用性列表=复制字符串列表('availability',子句['values'])
            校验允许值('availability',可用性列表,['live','persisted'])
            副本.append({'kind':'availability','values':可用性列表})
        else:
            未知过滤器(子句)
    return 副本

def 物化会话事件结果过滤器(过滤器列表):
    '在跨过异步边界之前复制并校验事件过滤器'
    校验数组(过滤器列表)
    副本=[]
    for 子句 in 过滤器列表:
        种类=子句['kind']
        if 种类 in ('seq','time'):
            副本.append(复制区间(种类,子句))
        elif 种类=='type':
            副本.append({'kind':'type','values':复制字符串列表('type',子句['values'])})
        elif 种类=='surface':
            面位置列表=复制字符串列表('surface',子句['values'])
            校验允许值('surface',面位置列表,['current','shadowed','log-only'])
            副本.append({'kind':'surface','values':面位置列表})
        elif 种类=='text':
            文本=子句['text']
            if not isinstance(文本,str):
                raise 非法过滤('文本过滤器的 text 必须是字符串')
            副本.append({'kind':'text','text':文本})
        else:
            未知过滤器(子句)
    return 副本

def 编译会话文本过滤器(文本):
    '编译字面、大小写不敏感、空白灵活的语义文本匹配'
    修剪=文本.strip()
    if len(修剪)==0:
        raise 会话查询过滤非法('会话文本过滤器必须包含非空白文本')
    片段=[re.escape(段) for 段 in 空白切分.split(修剪)]
    模式='\\s+'.join(片段)#词与词之间仍按空白匹配
    return re.compile(模式,re.IGNORECASE|re.ASCII)

def 会话谓词(子句):
    '编译一条逻辑会话过滤器为谓词'
    种类=子句['kind']
    # 每种 kind 的闭包只捕获已经校验过的值
    if 种类=='id':
        标识列表=子句['values']
        def 按标识(记录):
            'id 在列表'
            return 记录.会话头['id'] in 标识列表
        return 按标识
    if 种类=='cwd':
        目录列表=子句['values']
        def 按目录(记录):
            'cwd 或 null'
            会话头=记录.会话头
            目录=会话头['cwd'] if 'cwd' in 会话头 else None
            return 目录 in 目录列表
        return 按目录
    if 种类=='created-at':
        区间=校验区间('created-at',子句)
        def 按创建(记录):
            '创建时间区间'
            return 落在区间内(记录.会话头['createdAt'],区间)
        return 按创建
    if 种类=='parent':
        父标识列表=子句['values']
        def 按父(记录):
            '父或 null'
            会话头=记录.会话头
            父会话=会话头['parentSession'] if 'parentSession' in 会话头 else None
            return 父会话 in 父标识列表
        return 按父
    if 种类=='availability':
        可用性列表=子句['values']
        校验允许值('availability',可用性列表,['live','persisted'])
        def 按可用性(记录):
            '任一可用性命中'
            for 过滤值 in 可用性列表:
                if 过滤值=='live' and 记录.是否活会话:
                    return True
                if 过滤值=='persisted' and 记录.已持久:
                    return True
            return False
        return 按可用性
    return 未知过滤器(子句)

def 事件谓词(子句):
    '编译一条事件过滤器为谓词'
    种类=子句['kind']
    # 每种 kind 的闭包只捕获已经校验过的值
    if 种类=='seq':
        区间=校验区间('seq',子句)
        def 按序号(文档):
            '序号区间'
            return 落在区间内(文档.序号,区间)
        return 按序号
    if 种类=='time':
        区间=校验区间('time',子句)
        def 按时间(文档):
            '时间区间'
            return 落在区间内(文档.时间,区间)
        return 按时间
    if 种类=='type':
        事件类型列表=子句['values']
        def 按类型(文档):
            '类型在列表'
            return 文档.类型 in 事件类型列表
        return 按类型
    if 种类=='surface':
        面位置列表=子句['values']
        校验允许值('surface',面位置列表,['current','shadowed','log-only'])
        def 按面(文档):
            '面在列表'
            return 文档.表面 in 面位置列表
        return 按面
    if 种类=='text':
        模式=编译会话文本过滤器(子句['text'])
        def 按文本(文档):
            '语义文本匹配'
            return 模式.search(文档.文本) is not None
        return 按文本
    return 未知过滤器(子句)

def 复制字符串列表(名,字符串列表):
    '复制并校验字符串列表'
    if not isinstance(字符串列表,list) or any(not isinstance(成员,str) for 成员 in 字符串列表):
        raise 非法过滤(名+' 过滤器的值必须是字符串数组')
    return list(字符串列表)

def 复制可空字符串列表(名,可空字符串列表):
    '复制并校验字符串或 null 列表'
    if not isinstance(可空字符串列表,list) or any(成员 is not None and not isinstance(成员,str) for 成员 in 可空字符串列表):
        raise 非法过滤(名+' 过滤器的值必须是字符串或 null 的数组')
    return list(可空字符串列表)

def 校验数组(待验值):
    '过滤器必须是数组'
    if not isinstance(待验值,list):
        raise 非法过滤('filters 必须是数组')

def 复制区间(种类,区间):
    '复制并校验区间过滤器'
    副本={'kind':种类}
    if 'from' in 区间 and 区间['from'] is not None:
        副本['from']=区间['from']
    if 'to' in 区间 and 区间['to'] is not None:
        副本['to']=区间['to']
    校验区间(种类,副本)
    return 副本

def 未知过滤器(子句):
    '未知过滤器 kind 大声失败'
    种类=子句['kind'] if 'kind' in 子句 else None
    展示='"'+种类+'"' if isinstance(种类,str) else '（缺失）'
    raise 非法过滤('未知的过滤器种类 '+展示)

def 校验允许值(名,候选列表,允许):
    '断言过滤器值落在允许表'
    for 过滤值 in 候选列表:
        if 过滤值 not in 允许:
            raise 会话查询过滤非法('会话 '+名+' 过滤器含有未知值「'+str(过滤值)+'」')

def 校验区间(名,区间):
    '校验闭区间端点'
    下界=区间['from'] if 'from' in 区间 else None
    上界=区间['to'] if 'to' in 区间 else None
    if 下界 is not None and (isinstance(下界,bool) or not isinstance(下界,(int,float))):
        raise 非法区间(名,'from 必须是有限数')
    if 上界 is not None and (isinstance(上界,bool) or not isinstance(上界,(int,float))):
        raise 非法区间(名,'to 必须是有限数')
    if 下界 is not None and 上界 is not None and 下界>上界:
        raise 非法区间(名,'from 必须小于或等于 to')
    return 区间

def 落在区间内(待验值,区间):
    '值是否落在闭区间内'
    下界=区间['from'] if 'from' in 区间 else None
    上界=区间['to'] if 'to' in 区间 else None
    if 下界 is not None and 待验值<下界:
        return False
    if 上界 is not None and 待验值>上界:
        return False
    return True

def 非法区间(名,细节):
    '包装区间错误'
    return 非法过滤(名+' filter '+细节)

def 非法过滤(细节):
    '包装过滤错误'
    return 会话查询过滤非法('session '+细节)
