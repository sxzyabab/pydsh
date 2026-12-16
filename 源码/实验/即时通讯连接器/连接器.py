'运行期创建的即时通讯机器人。平台插件登记一个平台上的机器人怎么跑；连接器把每条机器人的记录与密钥存下来，'
'把每个启用的机器人当作其平台插件上下文里的一个适配器实例运行，并把该机器人的准入规则交给即时通讯宿主'
import secrets,threading
from ...依赖.cordis import 服务
from ...依赖.schemastery import 数据校验错误
from ...基础设施.通用工具 import 当前毫秒
from ..即时通讯 import 即时通讯错误
from .异常 import (
    即时通讯连接器错误,
    即时通讯连接器配置错误,
    即时通讯连接器冲突,
    即时通讯连接器不存在,
    即时通讯连接器不可用,
)
from .键 import 机器人凭据键
from .类型 import 准入规则,机器人,运行状态,规范化准入
from .状态 import 连接器域声明

__all__=['即时通讯连接器']

密钥记录种类='grant'

################################ 服务 ################################

class 即时通讯连接器(服务):
    '平台登记、机器人记录与密钥、适配器生命周期和准入'
    依赖=['im','satori','storageDomain','credentials']

    def __init__(自身,上下文):
        '记下主场上下文，装好登录事件与空表'
        super().__init__(上下文,'imConnector')
        自身.主场=上下文
        自身.锁=threading.RLock()
        自身.条目表={}
        自身.登记表={}
        自身.观察者=set()
        自身.域=None

        def 登录已登记(会话):
            '适配器通过登录事件报告连接状态与自身用户；只关心已存机器人的标识'
            for 候选 in 自身.列出机器人():
                if 候选['satoriId']==会话['bot']['id']:
                    自身.通知变化()
                    return

        for 事件名 in ('login-added','login-updated','login-removed'):
            上下文.监听(事件名,登录已登记)

    def 初始化(自身):
        '打开 im_connector 域，装载已存机器人并给出各条准入；拆除时停掉适配器再关域'
        with 自身.锁:
            自身.域=自身.主场.storageDomain.open(连接器域声明)
            for 机器人标识,记录 in 自身.域.table('bots').entries():
                条目={
                    'bot':机器人(记录),
                    'state':运行状态('unavailable' if 记录['enabled'] else 'stopped'),
                    'revision':0,
                    'withdraw':None,
                    'run':None,
                }
                自身.条目表[机器人标识]=条目
                try:
                    自身.提供准入(条目)
                except (即时通讯连接器错误,即时通讯错误) as 错误:
                    #宿主拒绝一条准入规则时该机器人不接收任何消息，其余机器人照常启动
                    自身.主场.日志.错误(f'im-connector：机器人 {机器人标识} 的准入规则被拒绝：{错误}')

        def 寿命():
            '先停适配器、撤准入，最后关域'
            def 拆除():
                with 自身.锁:
                    域=自身.域
                    自身.域=None
                    for 条目 in list(自身.条目表.values()):
                        try:
                            自身.停止适配器(条目)
                            自身.撤回准入(条目)
                        except Exception as 错误:
                            #单个适配器停不下来不能挡住其余机器人与关域，框架会把失败写进日志
                            自身.主场.日志.警告(f'im-connector：拆除机器人时出错：{错误}')
                域.close()
            return 拆除

        自身.主场.副作用(寿命,'im-connector')

    def 登记平台(自身,平台):
        '登记一个平台，直到返回的函数撤掉它。平台 id 在活动登记里唯一'
        平台标识=平台['id']
        with 自身.锁:
            if 平台标识 in 自身.登记表:
                raise 即时通讯连接器冲突(f'即时通讯连接器平台 {平台标识} 已经登记')
            自身.登记表[平台标识]={'platform':平台,'ctx':自身.所属上下文}
            自身.协调平台(平台标识)
        已撤回=[]

        def 撤回():
            '撤掉登记并停掉该平台的机器人；重复调用是空操作'
            with 自身.锁:
                if len(已撤回)>0:
                    return
                已撤回.append(True)
                自身.登记表.pop(平台标识,None)
                自身.协调平台(平台标识)
        return 撤回

    def 平台标识表(自身):
        '活动平台登记的 id，按登记顺序'
        with 自身.锁:
            return list(自身.登记表)

    def 观察(自身,监听):
        '跟随平台、已存机器人与运行状态的变化。返回停止跟随的函数'
        自身.观察者.add(监听)

        def 停止():
            '摘掉这个监听'
            自身.观察者.discard(监听)
        return 停止

    def 通知变化(自身):
        '告诉每个观察者状态可能变了'
        for 监听 in list(自身.观察者):
            try:
                监听()
            except Exception as 错误:
                #一个坏的观察者不能挡住其余观察者，也不能让变更本身失败
                自身.主场.日志.警告(f'im-connector：一个观察者失败：{错误}')

    def 列出机器人(自身):
        '全部已存机器人，按创建顺序'
        with 自身.锁:
            return [条目['bot'] for 条目 in 自身.条目表.values()]

    def 获取机器人(自身,机器人标识):
        '按标识取一个已存机器人；没有就是 None'
        with 自身.锁:
            条目=自身.条目表.get(机器人标识)
            return None if 条目 is None else 条目['bot']

    def 机器人状态(自身,机器人标识):
        '运行状态。运行中的机器人报告适配器当前的连接状态与自身用户头像'
        with 自身.锁:
            条目=自身.要求条目(机器人标识)
            状态=条目['state']
            if 状态['kind']!='running':
                return 状态
            撒托里标识=条目['bot']['satoriId']
        for 候选 in 自身.主场.bots:
            if 候选.id!=撒托里标识:
                continue
            用户=getattr(候选,'user',None)
            return 运行状态('running',候选.status,None if 用户 is None else 用户.avatar)
        return 运行状态('running')

    def 用户头像(自身,机器人标识,用户标识):
        '平台用户在该机器人应用眼里的头像地址；平台未登记或不提供就是 None'
        with 自身.锁:
            条目=自身.要求条目(机器人标识)
            登记=自身.登记表.get(条目['bot']['platform'])
        if 登记 is None or 'userAvatar' not in 登记['platform']:
            return None
        return 登记['platform']['userAvatar'](条目['bot'],用户标识)

    def 创建机器人(自身,输入):
        '存一条机器人，平台已登记且启用时立刻启动。抛错时什么都没存'
        with 自身.锁:
            return 自身.存入(输入)

    def 更新机器人(自身,机器人标识,补丁):
        '替换已存机器人的字段。新选项重启适配器；新标签或准入不重启'
        #按补丁拼下一条；标签被清空就拒绝
        with 自身.锁:
            条目=自身.要求条目(机器人标识)
            原=条目['bot']
            下一={
                'id':原['id'],
                'platform':原['platform'],
                'label':原['label'] if 补丁.get('label') is None else 补丁['label'],
                'appId':原['appId'],
                'satoriId':原['satoriId'],
                'options':dict(原['options']) if 补丁.get('options') is None else dict(补丁['options']),
                'owner':原['owner'],
                'enabled':原['enabled'] if 补丁.get('enabled') is None else 补丁['enabled'],
                'access':规范化准入(原['access']) if 补丁.get('access') is None else 规范化准入(补丁['access']),
                'createdAt':原['createdAt'],
                'updatedAt':当前毫秒(),
            }
            if len(下一['label'].strip())==0:
                raise 即时通讯连接器配置错误('即时通讯机器人需要一个标签')
            #选项或准入变了先校验，再落盘
            登记=自身.登记表.get(下一['platform'])
            if 补丁.get('options') is not None and 登记 is not None:
                解析选项(登记['platform'],下一['options'])
            if 补丁.get('access') is not None:
                自身.检查准入(机器人标识,下一['satoriId'],下一['access'])
            自身.域.table('bots')[机器人标识]=下一
            条目['bot']=机器人(下一)
            #选项变了加修订号；准入或启用变了重提供规则，然后协调
            if 补丁.get('options') is not None:
                条目['revision']=条目['revision']+1
            if 补丁.get('access') is not None or 补丁.get('enabled') is not None:
                自身.提供准入(条目)
            自身.协调(条目)
            return 条目['bot']

    def 设置密钥(自身,机器人标识,密钥):
        '替换机器人密钥并重启适配器'
        with 自身.锁:
            条目=自身.要求条目(机器人标识)
            if len(密钥)==0:
                raise 即时通讯连接器配置错误('即时通讯机器人需要一个密钥')
            自身.写入密钥(机器人标识,密钥)
            条目['revision']=条目['revision']+1
            自身.协调(条目)

    def 移除机器人(自身,机器人标识):
        '停掉并删除机器人、它的准入规则与密钥。平台上的应用原样保留'
        with 自身.锁:
            条目=自身.要求条目(机器人标识)
            自身.停止适配器(条目)
            自身.域.table('bots').pop(机器人标识)
            自身.条目表.pop(机器人标识,None)
            自身.撤回准入(条目)
            自身.删除密钥(机器人标识)

    def 开通机器人(自身,请求):
        '通过平台与人类的开通对话创建一个平台应用，随后按创建的方式存下并启动机器人'
        #平台必须能开通；标签和选项先过模式
        with 自身.锁:
            登记=自身.要求登记(请求['platform'])
        平台=登记['platform']
        if 'provision' not in 平台:
            raise 即时通讯连接器不可用(f'即时通讯连接器平台 {平台["id"]} 不能创建应用')
        if len(请求['label'].strip())==0:
            raise 即时通讯连接器配置错误('即时通讯机器人需要一个标签')
        请求选项={} if 请求.get('options') is None else dict(请求['options'])
        选项=解析选项(平台,请求选项)
        交互=请求['interaction']
        日志=自身.主场.日志

        def 通报(通告):
            '把开通页的提示交给人类那一面；它渲染不了也不能让开通失败'
            try:
                交互['notify'](通告)
            except Exception as 错误:
                #连接已断的界面会丢掉这条提示，开通本身照常
                日志.警告(f'im-connector：交互面渲染提示失败：{错误}')

        def 提问(问题):
            '把问题交给人类那一面并等回答'
            return 交互['prompt'](问题)

        #问过人类之后，要求放行所有者却没报告就拒绝
        已开通=平台['provision']({
            'options':选项,'label':请求['label'],'notify':通报,'prompt':提问,
        })
        所有者=已开通.get('owner')
        if 请求.get('admitOwner') is True and 所有者 is None:
            #照原样存下就等于放行每个发送者，而不是扫码的那个人
            raise 即时通讯连接器配置错误(f'即时通讯连接器平台 {平台["id"]} 没有报告要放行的所有者')
        准入=规范化准入(请求['access'])
        if 请求.get('admitOwner') is True and 所有者 is not None and 所有者 not in 准入['users']:
            准入['users']=准入['users']+[所有者]
        合并选项=dict(请求选项)
        if 已开通.get('options') is not None:
            合并选项.update(已开通['options'])
        #开通结果按创建的方式存下并启动
        with 自身.锁:
            return 自身.存入({
                'platform':请求['platform'],
                'label':请求['label'],
                'appId':已开通['appId'],
                'secret':已开通['secret'],
                'options':合并选项,
                'owner':所有者,
                'enabled':请求.get('enabled'),
                'access':准入,
            })

    def 检查就绪(自身,机器人标识):
        '查看机器人的平台应用是否已经配好。平台不检查时返回 unknown'
        with 自身.锁:
            条目=自身.要求条目(机器人标识)
            登记=自身.要求登记(条目['bot']['platform'])
        平台=登记['platform']
        if 'check' not in 平台:
            return {'kind':'unknown','error':f'即时通讯连接器平台 {平台["id"]} 不检查应用'}
        选项=解析选项(平台,条目['bot']['options'])
        return 平台['check'](条目['bot'],选项,自身.读取密钥(机器人标识))

    def 存入(自身,输入):
        '存一条机器人并启动它。调用方已持有锁'
        #标签、应用 id、密钥和选项先齐
        登记=自身.要求登记(输入['platform'])
        平台=登记['platform']
        if len(输入['label'].strip())==0 or len(输入['appId'].strip())==0 or len(输入['secret'])==0:
            raise 即时通讯连接器配置错误('即时通讯机器人需要标签、应用 id 与密钥')
        选项=解析选项(平台,{} if 输入.get('options') is None else dict(输入['options']))
        撒托里标识=平台['satoriId'](输入['appId'])
        #satori 标识不能和已有机器人撞车，准入先让宿主判一遍
        for 候选 in 自身.条目表.values():
            if 候选['bot']['satoriId']==撒托里标识:
                raise 即时通讯连接器冲突(f'{撒托里标识} 已经有一个即时通讯机器人')
        机器人标识='bot-'+secrets.token_hex(6)
        准入=规范化准入(输入['access'])
        自身.检查准入(机器人标识,撒托里标识,准入)
        此刻=当前毫秒()
        记录={
            'id':机器人标识,
            'platform':输入['platform'],
            'label':输入['label'],
            'appId':输入['appId'],
            'satoriId':撒托里标识,
            'options':选项,
            'owner':输入.get('owner'),
            'enabled':True if 输入.get('enabled') is None else 输入['enabled'],
            'access':准入,
            'createdAt':此刻,
            'updatedAt':此刻,
        }
        #密钥先写，记录落盘后再提供准入并协调
        自身.写入密钥(机器人标识,输入['secret'])
        try:
            自身.域.table('bots')[机器人标识]=记录
        except Exception:
            '记录写不进去就把刚写的密钥删回，失败的调用不留半条机器人'
            自身.删除密钥(机器人标识)
            raise
        条目={'bot':机器人(记录),'state':运行状态('stopped'),'revision':0,'withdraw':None,'run':None}
        自身.条目表[机器人标识]=条目
        自身.提供准入(条目)
        自身.协调(条目)
        return 条目['bot']

    def 要求条目(自身,机器人标识):
        '按标识取内部条目；没有就拒绝'
        条目=自身.条目表.get(机器人标识)
        if 条目 is None:
            raise 即时通讯连接器不存在(f'没有即时通讯机器人 {机器人标识}')
        return 条目

    def 要求登记(自身,平台标识):
        '按平台标识取活动登记；没有就拒绝'
        登记=自身.登记表.get(平台标识)
        if 登记 is None:
            raise 即时通讯连接器不可用(f'即时通讯连接器平台 {平台标识} 没有登记')
        return 登记

    def 检查准入(自身,机器人标识,撒托里标识,准入):
        '让宿主先判一遍准入，什么都不会被存下'
        try:
            自身.主场.im.准入规则.检查(准入规则(机器人标识,撒托里标识,准入))
        except 即时通讯错误 as 错误:
            raise 即时通讯连接器配置错误(f'机器人 {机器人标识} 的准入不合法：{错误}') from None

    def 提供准入(自身,条目):
        '按当前记录提供、替换或撤回机器人准入规则'
        自身.撤回准入(条目)
        机器人记录=条目['bot']
        if not 机器人记录['enabled']:
            return
        条目['withdraw']=自身.主场.im.准入规则.提供(
            准入规则(机器人记录['id'],机器人记录['satoriId'],机器人记录['access']))

    def 撤回准入(自身,条目):
        '摘掉机器人当前的准入规则'
        撤回=条目['withdraw']
        条目['withdraw']=None
        if 撤回 is not None:
            撤回()

    def 协调平台(自身,平台标识):
        '平台登记或撤回后，重新协调它名下的全部机器人'
        for 条目 in list(自身.条目表.values()):
            if 条目['bot']['platform']==平台标识:
                自身.协调(条目)

    def 协调(自身,条目):
        '启停一个机器人的适配器，让它与记录和平台登记一致'
        机器人记录=条目['bot']
        登记=自身.登记表.get(机器人记录['platform'])
        运行=条目['run']
        if 运行 is not None:
            失效=运行['registration'] is not 登记 or 运行['revision']!=条目['revision'] or not 机器人记录['enabled']
            if 失效:
                自身.停止适配器(条目)
        if not 机器人记录['enabled']:
            条目['state']=运行状态('stopped')
        elif 登记 is None:
            条目['state']=运行状态('unavailable')
        elif 条目['run'] is None:
            自身.启动适配器(条目,登记)

    def 启动适配器(自身,条目,登记):
        '把机器人当作平台适配器的一个实例启动在登记该平台的上下文里'
        机器人记录=条目['bot']
        for 候选 in 自身.主场.bots:
            if 候选.id==机器人记录['satoriId']:
                条目['state']=运行状态('conflict')
                return
        平台=登记['platform']
        try:
            密钥=自身.读取密钥(机器人记录['id'])
            配置=平台['adapterConfig'](机器人记录,解析选项(平台,机器人记录['options']),密钥)
        except 即时通讯连接器错误 as 错误:
            条目['state']=运行状态('failed',错误=str(错误))
            return
        条目['state']=运行状态('starting')
        自身.通知变化()
        纤程=登记['ctx'].启动插件(平台['adapter'],配置)
        条目['run']={'fiber':纤程,'revision':条目['revision'],'registration':登记}
        try:
            纤程.等待()
            条目['state']=运行状态('running')
        except Exception as 错误:
            #适配器插件决定自己抛什么类型，这里只能整体收住并记成 failed
            条目['state']=运行状态('failed',错误=str(错误))

    def 停止适配器(自身,条目):
        '停掉机器人的适配器实例'
        运行=条目['run']
        条目['run']=None
        if 运行 is not None:
            运行['fiber'].拆除()

    def 读取密钥(自身,机器人标识):
        '读机器人的应用密钥；记录缺失或形态不对都算没配密钥'
        记录=自身.主场.credentials.读取记录(机器人凭据键(机器人标识))
        if 记录 is None or 记录['kind']!=密钥记录种类:
            raise 即时通讯连接器配置错误(f'即时通讯机器人 {机器人标识} 缺少密钥')
        载荷=记录['payload']
        if not isinstance(载荷,dict) or not isinstance(载荷.get('secret'),str):
            raise 即时通讯连接器配置错误(f'即时通讯机器人 {机器人标识} 缺少密钥')
        return 载荷['secret']

    def 写入密钥(自身,机器人标识,密钥):
        '写机器人密钥'
        载荷={'secret':密钥}

        def 换新(当前):
            '凭据面的读改写回调：整条替换'
            return {'kind':密钥记录种类,'payload':载荷}

        自身.主场.credentials.修改记录(机器人凭据键(机器人标识),换新)

    def 删除密钥(自身,机器人标识):
        '删机器人密钥'
        自身.主场.credentials.删除记录(机器人凭据键(机器人标识))


def 解析选项(平台,选项):
    '用平台的选项模式解析机器人选项；模式拒绝时换成连接器错误'
    try:
        return 平台['options'].校验数据(选项)
    except (数据校验错误,ValueError) as 错误:
        raise 即时通讯连接器配置错误(f'即时通讯连接器平台 {平台["id"]} 的选项不合法：{错误}') from None
