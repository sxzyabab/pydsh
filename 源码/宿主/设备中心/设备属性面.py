'设备中心的属性登记与订阅面：目录属性、生命周期快照与逐行观察'
from ...工具.值 import 是否json值
from .异常 import 设备中心错误, 设备身份非法错误, 设备重复登记错误
from .登出 import 不可传, 公开详情检查
from .行 import 行投影

__all__=['设备属性面','属性快照','复制值']

def 属性快照(值):
    '属性值必须是能原样传出去的 JSON，且不能含 __proto__ 键'
    if 是否json值(值) is not True:
        return 不可传
    检查=公开详情检查(值)
    if 检查 is 不可传:
        return 不可传
    return 检查

def 复制值(值):
    '按 JSON 结构复制一份。属性值不共享给调用方'
    if isinstance(值,dict):
        return {键:复制值(项) for 键,项 in 值.items()}
    if isinstance(值,list):
        return [复制值(项) for 项 in 值]
    return 值

class 设备属性面:
    '目录属性与订阅'

    def 登记属性(自身, 键, 合并=None):
        '占用一个目录属性。拆除登记时从全部设备上摘掉这个属性'
        自身._断言可用()
        if 键=='__proto__':
            raise 设备身份非法错误('目录传不出名为 __proto__ 的属性','DEVICE_HUB_INVALID_ATTRIBUTE')
        if 键 in 自身.属性主表:
            raise 设备重复登记错误('设备属性「'+键+'」已经有写入方','DEVICE_HUB_DUPLICATE')
        主={'merge':合并}

        def 清键():
            '清掉这个键在所有设备上的取值'
            自身._清属性键(键)

        def 安装():
            '进入作用域时占住这个键，离开时摘掉键与全部取值'
            自身.属性主表[键]=主

            def 拆除():
                '摘掉键，并从每台设备上删掉它的取值'
                自身.属性主表.pop(键,None)
                自身.观察台.批量(清键)
            return 拆除
        拆除键=自身.上下文.副作用(安装,'device-hub: attribute')

        def 断言主():
            '这次登记还是当前的主'
            自身._断言可用()
            if 自身.属性主表.get(键) is not 主:
                raise 设备中心错误('设备属性登记已经结束','DEVICE_HUB_ATTRIBUTE_DISPOSED')

        def 设值(标识,值):
            '给已有设备写一个属性值'
            快照=属性快照(值)
            if 快照 is 不可传:
                raise 设备身份非法错误(
                    '设备属性需要无损 JSON，且不能含 __proto__ 键','DEVICE_HUB_INVALID_ATTRIBUTE')
            断言主()
            行=自身.行表.get(标识)
            if 行 is None:
                raise 设备身份非法错误('设备「'+str(标识)+'」不在目录里','DEVICE_HUB_UNKNOWN_DEVICE')
            行.属性表[键]=快照
            自身._发布设备(标识)

        def 删值(标识):
            '删掉一台设备上的这个属性值，返回原先有没有'
            断言主()
            行=自身.行表.get(标识)
            删掉=False
            if 行 is not None and 键 in 行.属性表:
                del 行.属性表[键]
                删掉=True
            if 删掉 is True:
                自身._发布设备(标识)
            return 删掉

        return {'set':设值,'delete':删值,'dispose':拆除键}

    def 观察生命周期(自身, 监听):
        '先收一份当前目录快照，之后按提交顺序收成员与绑定变更'
        自身._断言可用()
        绑定表=[]
        for 对等,绑定项 in 自身.对等表.items():
            绑定表.append({'peerId':对等.标识,'deviceId':绑定项.行.身份['id']})
        return 自身.观察台.观察(自身.上下文,监听,{
            'type':'snapshot',
            'devices':[行投影(行) for 行 in 自身.行表.values()],
            'bindings':绑定表,
        })

    def 观察设备(自身, 标识, 监听):
        '跟踪一台设备的记录。行不在时快照里的设备为 None'
        return 自身.观察台.观察设备(自身.上下文,标识,监听,自身.取设备(标识))

    def 观察目录(自身, 监听):
        '跟踪整份目录：先给全部行，再给逐行变更'
        自身._断言可用()
        return 自身.观察台.观察目录(
            自身.上下文,监听,[行投影(行) for 行 in 自身.行表.values()])
