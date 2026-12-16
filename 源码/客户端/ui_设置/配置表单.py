'设置域的门面：命名空间读取句柄与有序写入。权威在设置服务，界面不另存一份'
from ...依赖.cordis import 服务
from .开发者工具 import 开发者工具偏好
from .开发者工具设置 import 开发者工具命名空间
from .配置表单类型 import 就绪,不可用
from .异常 import 设置错误

__all__=['配置表单','配置表单集','设置解析值变了','设置文档变了','设置命名空间变了']

#设置服务广播的三条事实。组件按名字订阅，醒来重读，载荷一律丢掉
设置解析值变了='settings/updated'#解析值变了，载荷是命名空间
设置文档变了='settings/document-updated'#原始节变了，载荷是命名空间与修订
设置命名空间变了='settings/namespaces-changed'#命名空间登记或摘掉


class 配置表单:
    '一个命名空间的读取与写入句柄。不缓存，每次直接问设置服务'
    def __init__(自身,上下文,命名空间):
        '记下调用方上下文与命名空间'
        自身.上下文=上下文
        自身.命名空间=命名空间

    def 读描述(自身):
        '''这一命名空间当前的分层描述。

        设置服务还没挂上是当前已知状态，此时按不可用交出，不抛异常：
        界面照常渲染，只是这一页标为不可用、不可写。
        '''
        设置=自身.上下文.获取服务('settings',False)
        if 设置 is None:
            return {'status':不可用,'value':None,'base':None,'user':None,'revision':None,'writable':False}
        行=None
        for 候选 in 设置.describe({'redactSecrets':True}):
            if 候选['ns']==自身.命名空间:
                行=候选
                break
        可写=设置.writable is True
        if 行 is None:
            return {'status':不可用,'value':None,'base':None,'user':None,'revision':None,'writable':可写}
        return {
            'status':就绪,
            'value':行.get('value'),
            'base':行.get('base'),
            'user':行.get('user'),
            'revision':行.get('revision'),
            'writable':可写,
        }

    def 已接受值(自身):
        '当前已接受的解析值。未登记时为空'
        return 自身.读描述()['value']

    def set(自身,字段,值):
        '写一个标量字段'
        return 自身.mutate([{'op':'set','path':[字段],'value':值}])

    def unset(自身,字段):
        '清一个字段，让它重新继承组合层'
        return 自身.mutate([{'op':'unset','path':[字段]}])

    def mutate(自身,操作表,期望修订=None):
        '一次原子改写。表单表已拆时返回假；设置服务缺席时抛错说明功能未上线'
        if 自身.上下文.configForms.已拆除:
            return False
        设置=自身.上下文.获取服务('settings',False)
        if 设置 is None:
            raise 设置错误('设置还没上线：持久化写回未实现，暂时不能保存 "'+自身.命名空间+'"')
        设置.mutate(自身.命名空间,list(操作表),期望修订)
        return True


class 配置表单集(服务):
    '设置域的基础服务。偏好通过这份服务读写，不跨插件导入值'
    def __init__(自身,上下文):
        '登记 configForms，并持有命名空间句柄表'
        super().__init__(上下文,'configForms')
        自身.拥有方=上下文
        自身.已拆除=False
        自身.表单表={}
        自身.developerTools=开发者工具偏好(自身.get(开发者工具命名空间))

        def 寿命():
            '拆除后各句柄不再接受写入'
            def 拆():
                '标记拆除并清空表单表'
                自身.已拆除=True
                自身.表单表.clear()
            return 拆

        上下文.副作用(寿命,'ui-settings: config forms')

    def 订变化(自身,监听):
        '设置提交或登记后叫监听。事件只是唤醒，值重读'
        def 变化(*_位置参数):
            '服务端事件带载荷，这里转成无参回调'
            监听()

        拆解析值=自身.拥有方.监听(设置解析值变了,变化)
        拆文档=自身.拥有方.监听(设置文档变了,变化)
        拆命名空间=自身.拥有方.监听(设置命名空间变了,变化)

        def 退订():
            '三条服务端订阅一起退'
            拆命名空间()
            拆文档()
            拆解析值()
        return 退订

    def get(自身,入口标识):
        '取一个宿主插件入口的读取句柄。没有就建'
        已有=自身.表单表.get(入口标识)
        if 已有 is not None:
            return 已有
        表单=配置表单(自身.拥有方,入口标识)
        自身.表单表[入口标识]=表单
        return 表单

    def 在已提供期间(自身,命名空间表,登记):
        '任一命名空间在设置服务里登记着才登记。全没有，或调用方拆除时，拆掉登记'
        拆除器=[None]

        def 同步():
            '按当前设置描述挂上或拆掉。设置服务缺席时视为没有已提供命名空间'
            已提供=set()
            设置=自身.拥有方.获取服务('settings',False)
            if 设置 is not None:
                for 行 in 设置.describe({'redactSecrets':True}):
                    已提供.add(行['ns'])
            盯着=False
            for 名 in 命名空间表:
                if 名 in 已提供:
                    盯着=True
                    break
            if 盯着 and 拆除器[0] is None:
                拆除器[0]=登记(已提供)
            elif 盯着 is False and 拆除器[0] is not None:
                拆除器[0]()
                拆除器[0]=None

        退订=自身.订变化(同步)
        同步()

        def 停():
            '停止监视，并拆掉还活着的登记'
            退订()
            if 拆除器[0] is not None:
                拆除器[0]()
                拆除器[0]=None

        return 停
