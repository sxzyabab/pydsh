'把一份账号登记摊成注册表内部记录：取快照、组装条目、起停操作'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .异常 import 连接器账号错误

__all__=['连接器账号展示工具']


class 连接器账号展示工具:
    '账号登记摊成注册表内部记录'

    @staticmethod
    def 展示账号(视图:object,展示:可调用)->object:
        '把当前视图映射成插件页要显示的东西。注册方自己给展示回调'
        return 展示(视图)

    @staticmethod
    def 组装条目(键:str,包名值:str|None,操作表:list,展示:可调用,
                 快照:可调用,刷新:可调用,开始源:可调用,取消源:可调用)->dict:
        '把登记收成注册表内部记录。entry 每次被调用都重读账号源'

        def 取条目()->dict:
            '读一次账号源并组装这一份条目'
            视图=快照()
            操作=视图['operation'] if 'operation' in 视图 else None
            结果=视图['result'] if 'result' in 视图 else None
            提示=None
            if 结果 is not None and 结果['outcome']=='succeeded':
                for 候选 in 操作表:
                    if 候选['kind']==结果['kind']:
                        提示=候选['notice'] if 'notice' in 候选 else None
                        break
            条目={'key':键,'display':连接器账号展示工具.展示账号(视图,展示)}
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
            return 开始源(种类)

        def 取消(标识:object)->object:
            '交给账号源取消'
            return 取消源(标识)

        return {
            'packageName':包名值,
            'entry':取条目,
            'refresh':刷新,
            'start':开始,
            'cancel':取消,
        }
