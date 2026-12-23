'把一份账号登记摊成注册表内部记录：取快照、组装条目、起停操作'
from __future__ import annotations
from .异常 import 连接器账号错误

__all__=['展示账号','组装条目']


def 展示账号(视图:object,登记项:dict)->object:
    '把当前视图映射成插件页要显示的东西。注册方自己给 present'
    return 登记项['present'](视图)


def 组装条目(登记项:dict)->dict:
    '把登记项收成注册表内部记录。entry 每次被调用都重读账号源'
    键=登记项['key']
    包名值=登记项['packageName'] if 'packageName' in 登记项 else None
    来源=登记项['source']
    操作表=登记项['operations']

    def 取条目()->dict:
        '读一次账号源并组装这一份条目'
        视图=来源['snapshot']()
        操作=视图['operation'] if 'operation' in 视图 else None
        结果=视图['result'] if 'result' in 视图 else None
        提示=None
        if 结果 is not None and 结果['outcome']=='succeeded':
            for 候选 in 操作表:
                if 候选['kind']==结果['kind']:
                    提示=候选['notice'] if 'notice' in 候选 else None
                    break
        条目={'key':键,'display':展示账号(视图,登记项)}
        if 包名值 is not None:
            条目['packageName']=包名值
        if 操作 is not None:
            投影={'id':操作['id']}
            if 'authorizationUrl' in 操作:
                投影['authorizationUrl']=操作['authorizationUrl']
            条目['operation']=投影
        if 结果 is not None:
            投影={'id':结果['id']}
            if 提示 is not None:
                投影['notice']=提示
            条目['result']=投影
        return 条目

    def 开始(操作:object)->object:
        '只接受登记过的操作种类'
        种类=None
        for 候选 in 操作表:
            if 候选['kind']==操作:
                种类=候选['kind']
                break
        if 种类 is None:
            raise 连接器账号错误(f'connectorAccounts：{键} 没有页面操作 {操作}')
        return 来源['start'](种类)

    def 取消(标识:object)->object:
        '交给账号源取消'
        return 来源['cancel'](标识)

    return {
        'packageName':包名值,
        'entry':取条目,
        'refresh':来源['refresh'],
        'start':开始,
        'cancel':取消,
    }
