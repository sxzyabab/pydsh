'非所有者访问判定要碰到的资源。在查找和 Context 解析之前，从已校验参数读出'

全局资源=({'kind':'global'},)#没有具体资源时只碰到全局

def 读取(读取器,参数,缺席):
    '跑一个读取器。undefined 用缺席；空列表算无效'
    try:
        读取结果=读取器(*参数)
    except Exception:#读取器抛了就当资源无效
        return 'invalid'
    if 读取结果 is None:
        return 缺席
    if not isinstance(读取结果,list):
        return [读取结果]
    if len(读取结果)==0:
        return 'invalid'
    return 读取结果

def 收集(资源列表,种类,标识列表):
    '把一种资源的标识追加进去。任一畸形则整次无效'
    if 标识列表=='invalid':
        return False
    for 标识 in 标识列表:
        if not isinstance(标识,str) or 标识=='':
            return False
        资源列表.append({'kind':种类,'id':标识})
    return True

def 调用资源(typert,读取器表,描述符,参数,信号):
    '一次调用碰到的资源。无效时返回 None；什么都没碰到时只返回全局'
    #同一种后写盖住先写的，种类位置仍按首次插入
    来源={}
    for 条目 in typert.resources.entries():
        种类=条目['kind'] if isinstance(条目,dict) else 条目[0]
        字段=条目['field'] if isinstance(条目,dict) else 条目[1]
        def 获取默认值(描述符=描述符,参数=参数,字段=字段):
            '默认字段恰好一个标识；数组算无效'
            if any(参数项['wire']==字段 for 参数项 in 描述符['parameters']):
                标识=参数.get(字段)
            else:#顶层没有时，只用第一个对象参数
                标识=None
                找到=False
                for 参数项 in 描述符['parameters']:
                    参数值=参数.get(参数项['wire'])
                    if not isinstance(参数值,dict):
                        continue
                    找到=True
                    if 字段 not in 参数值:
                        标识=None
                    else:
                        标识=参数值[字段]
                    break
                if not 找到:#参数里没有对象就当缺席
                    标识=None
            if isinstance(标识,list):
                return 'invalid'
            if 标识 is None:
                return []
            return [标识]
        来源[种类]=获取默认值

    #Context 先于查找。省略的可选查找不命名资源
    标识表={}
    def 添加(种类,标识):
        '同一种按出现顺序追加'
        现存标识=标识表.get(种类)
        if 现存标识 is None:
            标识表[种类]=[标识]
        else:
            现存标识.append(标识)
    接收=描述符['invocation']
    if 接收['kind']=='context':
        宿主=typert.contexts.getHost(接收['context'])
        种类=None if 宿主 is None else 宿主.get('resource')
        if 种类 is not None:
            添加(种类,参数.get(接收['wire']))
    for 参数项 in 描述符['parameters']:
        if 参数项.get('lookup') is None:
            continue
        提供方=typert.lookups.get(参数项['lookup'])
        种类=None if 提供方 is None else 提供方.get('resource')
        标识=参数.get(参数项['wire'])
        if 种类 is not None and 标识 is not None:
            添加(种类,标识)
    for 种类,标识列表 in 标识表.items():
        def 获取查找结果(标识列表=标识列表):
            '这一类的查找标识'
            return 标识列表
        来源[种类]=获取查找结果

    #方法自己的读取器最后盖住。有取消位时信号放在末尾
    位置参数=None
    for 种类,读取器 in (读取器表 or {}).items():
        def 获取读取结果(读取器=读取器):
            '展开成位置参数再读'
            nonlocal 位置参数
            if 位置参数 is None:#几种读取器共用，只组一次
                位置参数=[参数.get(参数项['wire']) for 参数项 in 描述符['parameters']]
                if 描述符.get('cancellation') is not None:
                    位置参数.append(信号)
            return 读取(读取器,位置参数,[])#没有读到就给空列表，不当成全局
        来源[种类]=获取读取结果
    资源=[]
    for 种类,产出 in 来源.items():
        if not 收集(资源,种类,产出()):
            return None
    if len(资源)==0:
        return 全局资源
    return 资源

def 事件资源(读取器表,参数):
    '一条转发通知碰到的资源。读取器返回空则通知无效，而不是全局'
    声明=list((读取器表 or {}).items())
    if len(声明)==0:#没声明读取器时，整条通知只碰全局
        return 全局资源
    资源=[]
    for 种类,读取器 in 声明:
        if not 收集(资源,种类,读取(读取器,参数,'invalid')):#缺席也算无效
            return None
    return 资源

__all__=['调用资源','事件资源']
