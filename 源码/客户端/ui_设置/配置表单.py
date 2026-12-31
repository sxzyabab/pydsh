'设置域的门面：命名空间读取句柄与有序写入。权威在设置服务，界面不另存一份'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .开发者工具 import 开发者工具偏好
lazy from .开发者工具设置 import 开发者工具命名空间
lazy from .配置表单类型 import 表单快照
lazy from .异常 import 界面设置错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['配置表单','配置表单集','设置解析值变了','设置文档变了','设置命名空间变了']

#设置服务广播的三条事实。组件按名字订阅，醒来重读，载荷一律丢掉
设置解析值变了='settings/updated'#解析值变了，载荷是命名空间
设置文档变了='settings/document-updated'#原始节变了，载荷是命名空间与修订
设置命名空间变了='settings/namespaces-changed'#命名空间登记或摘掉


class 配置表单:
    '一个命名空间的读取与写入句柄。不缓存，每次直接问设置服务'
    def __init__(自身,上下文:上下文,命名空间:str):
        '记下调用方上下文与命名空间'
        自身.上下文=上下文
        自身.命名空间=命名空间

    ################################ 读 ################################

    def 读描述(自身)->dict:
        '''这一命名空间当前的分层描述，交给界面组件。

        设置服务还没挂上是当前已知状态，此时按不可用交出，不抛异常：
        界面照常渲染，只是这一页标为不可用、不可写。
        '''
        return 自身.读快照().成描述()

    def 读快照(自身)->表单快照:
        '这一命名空间当前的分层描述，对象形态。包内读字段用它，交出去用 读描述'
        设置=自身.上下文.获取服务('settings',False)
        if 设置 is None:
            return 表单快照.未暴露(False)
        可写=设置.可写 is True
        for 候选 in 设置.描述命名空间(True):
            if 候选.命名空间==自身.命名空间:
                return 表单快照.从描述行(候选,可写)
        return 表单快照.未暴露(可写)

    def 已接受值(自身)->object:
        '当前已接受的解析值。未登记时为空'
        return 自身.读快照().值

    ################################ 写 ################################

    def set(自身,字段:str,值:object)->bool:
        '写一个标量字段'
        return 自身.按路径改写([{'op':'set','path':[字段],'value':值}])

    def unset(自身,字段:str)->bool:
        '清一个字段，让它重新继承组合层'
        return 自身.按路径改写([{'op':'unset','path':[字段]}])

    def 按路径改写(自身,操作表:list,期望修订:int|None=None)->bool:
        '一次原子改写。表单表已拆时返回假；设置服务缺席时抛错说明功能未上线'
        if 自身.上下文.configForms.已拆除:
            return False
        设置=自身.上下文.获取服务('settings',False)
        if 设置 is None:
            raise 界面设置错误(f'设置还没上线：持久化写回未实现，暂时不能保存 "{自身.命名空间}"')
        设置.按路径改写(自身.命名空间,list(操作表),期望修订)
        return True


class 配置表单集(服务):
    '设置域的基础服务。偏好通过这份服务读写，不跨插件导入值'
    def __init__(自身,上下文:上下文):
        '登记 configForms，并持有命名空间句柄表'
        super().__init__(上下文,'configForms')
        自身.拥有方=上下文
        自身.已拆除=False
        自身.表单表={}
        自身.developerTools=开发者工具偏好(自身.get(开发者工具命名空间))

        def 寿命()->可调用:
            '拆除后各句柄不再接受写入'
            def 拆():
                '标记拆除并清空表单表'
                自身.已拆除=True
                自身.表单表.clear()
            return 拆
        上下文.副作用(寿命,'ui-settings: 配置表单')

    def 订变化(自身,监听:可调用)->可调用:
        '设置提交或登记后叫监听。事件只是唤醒，值重读'
        def 变化(*_位置参数:object):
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

    def get(自身,入口标识:str)->配置表单:
        '取一个宿主插件入口的读取句柄。没有就建'
        已有=自身.表单表.get(入口标识)
        if 已有 is not None:
            return 已有
        表单=配置表单(自身.拥有方,入口标识)
        自身.表单表[入口标识]=表单
        return 表单

    ################################ 在已提供期间 ################################

    def 在已提供期间(自身,命名空间表:list,登记:可调用)->可调用:
        '任一命名空间在设置服务里登记着才登记。全没有，或调用方拆除时，拆掉登记'
        已挂登记=None

        def 同步():
            '按当前设置描述挂上或拆掉。设置服务缺席时视为没有已提供命名空间'
            nonlocal 已挂登记
            已提供=set()
            设置=自身.拥有方.获取服务('settings',False)
            if 设置 is not None:
                for 行 in 设置.描述命名空间(True):
                    已提供.add(行.命名空间)
            盯着=False
            for 名 in 命名空间表:
                if 名 in 已提供:
                    盯着=True
                    break
            if 盯着 and 已挂登记 is None:
                已挂登记=登记(已提供)
            elif 盯着 is False and 已挂登记 is not None:
                已挂登记()
                已挂登记=None

        退订=自身.订变化(同步)
        同步()

        def 停():
            '停止监视，并拆掉还活着的登记'
            nonlocal 已挂登记
            退订()
            if 已挂登记 is not None:
                已挂登记()
                已挂登记=None
        return 停
