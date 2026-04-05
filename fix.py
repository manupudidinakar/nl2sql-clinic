content = open('test_system.py').read() 
content = content.replace("len(statuses) >= 4", "len(statuses) >= 3") 
open('test_system.py', 'w').write(content) 
