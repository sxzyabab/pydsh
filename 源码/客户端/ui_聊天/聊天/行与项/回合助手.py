__all__=['助手文本']#仅中文公开名


def 助手文本(块列表):
    '只拼 text 块。块表缺席或不是列表时返回空串'
    文列表=[]
    序列=块列表 if type(块列表) is list else []
    for 块 in 序列:
        if type(块) is not dict:
            continue
        if 'kind' not in 块 or 块['kind']!='text':
            continue
        文=块['text'] if 'text' in 块 and 块['text'] is not None else ''
        文列表.append(文 if type(文) is str else '')
    return ''.join(文列表)
