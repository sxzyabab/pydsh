import threading
from ...依赖.cordis import 服务
from ...依赖.工具 import 聚合错误,获取内部数据,设置内部数据
from .异常 import (
    终端后端清理错误,
    终端错误,
)

def 终端会话标识(标识文本):
    '把注册表签发的字符串打成 TerminalSessionId'
    return 标识文本

def 后台清除发送槽(记录,操作):
    '发送结束后清掉活动槽：成败都清'
    def 清发送槽():
        '发送结算后清槽，只为清槽所以不看成败'
        操作.done.wait()
        #后来的发送已经占上槽时，这次结束不能清掉它
        if 记录['active'] is 操作:
            记录['active']=None
    threading.Thread(target=清发送槽,daemon=True).start()

def 空释放名():
    '无名则无需释放'
    return

class 终端会话服务(服务):
    '可替换 PTY 后端与精确智能体会话的进程内注册表'
    可选依赖=['agents']
    def __init__(自身,上下文):
        '以 terminals 名注册服务，并在作用域拆除时清理全部 PTY'
        super().__init__(上下文,'terminals')
        自身.后端表={}
        自身.会话表={}
        #预留名、未发布搭建、所有者清理随作用域拆除摘掉
        自身.预留名表={}
        自身.未发布搭建表={}
        自身.所有者清理={}
        自身.下一序号=0
        自身.拆除中=False
        def 拆除体():
            '登记服务拆除'
            def 拆除():
                '清理全部 PTY'
                return 自身.拆除全部()
            return 拆除
        上下文.副作用(拆除体,'pty teardown')

    def 登记后端(自身,后端):
        """在本 effect 作用域登记一种后端类型。
        类型非空且唯一；返回只撤掉这一次贡献的 disposer。
        后端是对象
        """
        类型=后端.type
        if 类型 is None or len(类型)==0:
            raise 终端错误('pty 后端类型不得为空')
        if 类型 in 自身.后端表:
            raise 终端错误(f'名为「{类型}」的 PTY 后端已登记')
        def 挂上():
            '写入注册表并在拆除时删除'
            自身.后端表[类型]=后端
            def 撤贡献():
                '仍是自己才删'
                if 类型 in 自身.后端表 and 自身.后端表[类型] is 后端:
                    自身.后端表.pop(类型,None)
            return 撤贡献
        释放=自身.ctx.副作用(挂上,'pty.registerBackend()')
        def 同步拆除():
            '丢掉 effect 返回值的同步拆除'
            释放()
        return 同步拆除

    def 列出后端(自身):
        '按登记顺序列出已注册后端类型，返回新的类型名数组'
        return list(自身.后端表.keys())

    def 搭建(自身,所有者,请求,信号=None):
        '后端搭建成功后创建并发布会话，返回带开机信息的快照。失败时回滚关闭后再抛出'
        自身.断言可用()
        自身.确保所有者清理(所有者)
        类型=请求['type']
        后端=自身.后端表[类型] if 类型 in 自身.后端表 else None
        if 后端 is None:
            raise 终端错误(f'没有为「{类型}」登记的 PTY 后端')
        名称=请求['name'] if 'name' in 请求 else None
        if 名称 is not None and len(名称)==0:
            raise 终端错误('PTY 会话名不得为空')
        释放名=自身.预留名称(所有者,名称)
        搭建预留=自身.预留搭建(所有者)
        自身.下一序号=自身.下一序号+1
        会话标识=终端会话标识('pty-'+str(自身.下一序号))
        会话=None
        清理失败=None
        #名字占住之后才交给后端；发布前服务或所有者已失效就拒绝
        try:
            规格={
                'sessionId':会话标识,
                'owner':所有者,
                'type':类型,
            }
            if 名称 is not None:
                规格['name']=名称
            工作目录=请求['cwd'] if 'cwd' in 请求 else None
            if 工作目录 is not None:
                规格['cwd']=工作目录
            会话=后端.搭建(规格)
            if 自身.拆除中:
                raise 终端错误('PTY 服务正在拆除')
            if not 自身.是否在场所有者(所有者):
                raise 终端错误('PTY 所有者已不在场')
            记录={
                'id':会话标识,
                'owner':所有者,
                'name':名称,
                'type':类型,
                'session':会话,
                'active':None,
                'closing':None,
                '关闭错误':None,
            }
            自身.会话表[会话标识]=记录
            发布快照=自身.快照(记录,会话.motd)
        except Exception as 原失败:
            #没进注册表的会话在这里关掉；关闭再失败就和原失败一起抛出
            if isinstance(原失败,终端后端清理错误):
                清理失败={'error':原失败.清理错误}
            回滚失败=None
            if 会话 is not None and 会话标识 not in 自身.会话表:
                try:
                    会话.关闭('PTY 搭建已回滚')
                except Exception as 关闭错误:
                    回滚失败={'error':关闭错误}
            if 回滚失败 is not None:
                清理失败=回滚失败
            搭建预留['release'](清理失败)
            释放名()
            if 回滚失败 is not None:
                raise 聚合错误([原失败,回滚失败['error']],'PTY 搭建与回滚均失败')
            raise
        搭建预留['release'](清理失败)
        释放名()
        return 发布快照

    def 有所有者活动(自身,所有者):
        '测试精确所有者是否有已发布会话或未发布搭建；从搭建到关闭整段为真'
        未发布=自身.未发布搭建表[所有者] if 所有者 in 自身.未发布搭建表 else None
        if 未发布 is not None and len(未发布)>0:
            return True
        for 记录 in 自身.会话表.values():
            if 记录['owner'] is 所有者:
                return True
        return False

    def 开始发送(自身,所有者,标识,请求):
        '开始一次互斥的交互发送，返回可供前台等待或登记任务的在场操作句柄'
        记录=自身.期望已拥有(所有者,标识)
        if 记录['closing'] is not None:
            raise 终端错误(f'PTY 会话 {标识} 正在关闭')
        if 记录['active'] is not None:
            raise 终端错误(f'PTY 会话 {标识} 已有活动发送')
        操作=记录['session'].开始发送(请求)
        记录['active']=操作
        后台清除发送槽(记录,操作)
        return 操作

    def 读取回滚(自身,所有者,标识,请求=None):
        '从一次已拥有会话读取一页有界回滚'
        if 请求 is None:
            请求={}
        return 自身.期望已拥有(所有者,标识)['session'].读取回滚(请求)

    def 关闭(自身,所有者,标识,原因='model request'):
        '关闭一次已拥有会话，后端静止后移除。新关闭返回真，同一关闭已在进行中返回假'
        记录=自身.期望已拥有(所有者,标识)
        进行中的关闭=记录['closing']
        if 进行中的关闭 is not None:
            进行中的关闭.wait()
            if 记录['关闭错误'] is not None:
                raise 记录['关闭错误']
            return False
        关闭事件=threading.Event()
        记录['关闭错误']=None
        记录['closing']=关闭事件
        try:
            记录['session'].关闭(原因)
        except BaseException as 错误:
            #失败留给正在等这次关闭的人，并撤掉栅栏让他们醒来
            记录['关闭错误']=错误
            记录['closing']=None
            关闭事件.set()
            raise
        自身.会话表.pop(标识,None)
        关闭事件.set()
        return True

    def 列出(自身,所有者):
        '列出恰好一个所有者的新快照，按发布顺序'
        结果=[]
        for 记录 in 自身.会话表.values():
            if 记录['owner'] is 所有者:
                结果.append(自身.快照(记录))
        return 结果

    def 断言可用(自身):
        '服务拆除中则拒绝'
        if 自身.拆除中:
            raise 终端错误('PTY 服务正在拆除')

    def 是否在场所有者(自身,所有者):
        '未拆除且注册表仍是这个实例'
        if 获取内部数据(所有者,'终端.拆过的所有者',False):
            return False
        智能体注册表=自身.ctx.获取服务('agents',False)
        if 智能体注册表 is None:
            return False
        return 智能体注册表.获取(所有者.id) is 所有者

    def 确保所有者清理(自身,所有者):
        '经精确所有者的作用域挂接一次被等待的清理'
        if not 自身.是否在场所有者(所有者):
            raise 终端错误(f'智能体「{所有者.id}」不是已登记的 PTY 所有者')
        if 所有者 in 自身.所有者清理:
            return
        def 执行体():
            '挂接所有者清理'
            def 拆除():
                '清掉其 PTY'
                设置内部数据(所有者,'终端.拆过的所有者',True)
                自身.所有者清理.pop(所有者,None)
                return 自身.拆除所属(所有者)
            return 拆除
        拆下=所有者.ctx.副作用(执行体,'pty.ownerCleanup()')
        自身.所有者清理[所有者]=拆下

    def 预留名称(自身,所有者,名称):
        '预留所有者本地显示名；无名则返回空释放'
        if 名称 is None:
            return 空释放名
        for 记录 in 自身.会话表.values():
            if 记录['owner'] is 所有者 and 记录['name']==名称:
                raise 终端错误(f'PTY 会话名「{名称}」对本所有者已存在')
        if 所有者 not in 自身.预留名表:
            自身.预留名表[所有者]=set()
        预留名集=自身.预留名表[所有者]
        if 名称 in 预留名集:
            raise 终端错误(f'PTY 会话名「{名称}」正在创建')
        预留名集.add(名称)
        def 释放():
            '去掉此名；空了则摘所有者'
            预留名集.discard(名称)
            if len(预留名集)==0 and 所有者 in 自身.预留名表:
                自身.预留名表.pop(所有者,None)
        return 释放

    def 预留搭建(自身,所有者):
        '预留一次未发布搭建，返回释放句柄'
        结算=threading.Event()
        未发布={
            'owner':所有者,
            'settled':结算,
            'cleanupFailure':None,
        }
        if 所有者 not in 自身.未发布搭建表:
            自身.未发布搭建表[所有者]=[]
        自身.未发布搭建表[所有者].append(未发布)
        def 释放(清理失败):
            '记下清理失败；无失败则立刻摘掉；并标记已结算'
            未发布['cleanupFailure']=清理失败
            if 清理失败 is None:
                自身.摘掉未发布搭建(未发布)
            结算.set()
        return {
            'release':释放,
        }

    def 摘掉未发布搭建(自身,未发布):
        '从预留列表摘掉一次搭建'
        所有者=未发布['owner']
        if 所有者 not in 自身.未发布搭建表:
            return
        搭建列表=自身.未发布搭建表[所有者]
        try:
            搭建列表.remove(未发布)
        except ValueError:
            return
        if len(搭建列表)==0:
            自身.未发布搭建表.pop(所有者,None)

    def 取消未发布搭建(自身,所有者,原因):
        '等指定所有者或全部所有者的未发布搭建自己结束。有清理失败则聚合抛出'
        if 所有者 is None:
            待取消=[]
            for 列表 in list(自身.未发布搭建表.values()):
                待取消.extend(list(列表))
        elif 所有者 in 自身.未发布搭建表:
            待取消=list(自身.未发布搭建表[所有者])
        else:
            待取消=[]
        for 搭建 in 待取消:
            搭建['settled'].wait()
        失败列表=[]
        for 搭建 in 待取消:
            清理=搭建['cleanupFailure']
            if 清理 is not None:
                失败列表.append(清理['error'])
        for 搭建 in 待取消:
            自身.摘掉未发布搭建(搭建)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'回滚未发布 PTY 搭建失败')
        return None

    def 期望已拥有(自身,所有者,标识):
        '取已拥有记录；未知或他人会话则抛稳定错误'
        记录=自身.会话表[标识] if 标识 in 自身.会话表 else None
        if 记录 is None:
            raise 终端错误(f'未知 PTY 会话 {标识}')
        if 记录['owner'] is not 所有者:
            raise 终端错误(f'PTY 会话 {标识} 属于另一智能体')
        return 记录

    def 快照(自身,记录,开机信息=None):
        '组装所有者可见快照；传入开机信息时返回创建结果'
        #所有者可见字段用这些英文键
        结果={
            'sessionId':记录['id'],
            'type':记录['type'],
            'status':记录['session'].状态(),
        }
        名称=记录['name']
        if 名称 is not None:
            结果['name']=名称
        进程号=记录['session'].pid
        if 进程号 is not None:
            结果['pid']=进程号
        if 开机信息 is not None:
            结果['motd']=开机信息
        return 结果

    def 取消并关闭(自身,所有者,取消原因,关闭原因):
        '先取消未发布搭建，再关闭已发布会话。有失败则聚合抛出'
        失败列表=[]
        try:
            自身.取消未发布搭建(所有者,取消原因)
        except BaseException as 错误:
            #取消失败也要继续关已发布会话
            失败列表.append(错误)
        记录列表=[]
        for 记录 in list(自身.会话表.values()):
            if 所有者 is None or 记录['owner'] is 所有者:
                记录列表.append(记录)
        try:
            自身.关闭记录列表(记录列表,关闭原因)
        except BaseException as 错误:
            失败列表.append(错误)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'清理 PTY 生命周期失败')
        return None

    def 拆除所属(自身,所有者):
        '拆除一个所有者的全部 PTY。无论成败都清预留名'
        try:
            自身.取消并关闭(
                所有者,
                终端错误('PTY 所有者已不在场'),
                'PTY 所有者已拆除',
            )
        finally:
            自身.预留名表.pop(所有者,None)

    def 拆除全部(自身):
        '拆除服务上的全部 PTY。关闭失败仍会清空注册表并跑所有者清理，再抛出'
        自身.拆除中=True
        try:
            自身.取消并关闭(
                None,
                终端错误('PTY 服务正在拆除'),
                'PTY 服务已拆除',
            )
        finally:
            自身.后端表.clear()
            自身.预留名表.clear()
            自身.未发布搭建表.clear()
            清理器列表=list(自身.所有者清理.values())
            自身.所有者清理.clear()
            for 清理 in 清理器列表:
                清理()

    def 关闭记录列表(自身,记录列表,原因):
        '逐个关闭记录并等到静止。有失败则聚合抛出'
        失败列表=[]
        for 记录 in 记录列表:
            try:
                自身.关闭(记录['owner'],记录['id'],原因)
            except BaseException as 错误:
                失败列表.append(错误)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,f'关闭 {len(失败列表)} 个 PTY 会话失败')
        return None

__all__=['终端会话服务','终端错误']
default=终端会话服务
