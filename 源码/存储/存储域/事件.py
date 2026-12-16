'domain/changed 的载荷，键是协议不改写。put 带 value，全局槽的 table 和 key 都是空串'
__all__=['域变更']

def 域变更(域名,表,键,操作,值=None):
    '拼一条变更。监听方按 domain、table、key、operation 读，put 另有 value'
    载荷={'domain':域名,'table':表,'key':键,'operation':操作}
    if 操作=='put':
        载荷['value']=值
    return 载荷
