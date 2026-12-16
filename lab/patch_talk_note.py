p = '/app/workspace/living-net6/school/talk.py'; s = open(p).read()
anchor = "        net.note(said=bool(said), vpic=vpic.half() if vpic is not None else None, selfdrive=bool(free), praised=bool(m.get('praised')),"
i = s.find(anchor); assert i > 0, 'anchor not found'
j = s.find('\n', i); j = s.find('\n', j + 1)                  # the note call spans two lines: insert after the second
line = "        if th is not None and '_wish' in th and free: net.note(wishPress=bool(th['_wish'][2]), chosePress=bool(cmd_own[2]), planned=bool(th['_wish'][2]) != bool(cmd_own[2]))   # (life 7 plan, step 1) what it wished, what it chose after thinking\n"
if 'wishPress' not in s: s = s[:j+1] + line + s[j+1:]; open(p, 'w').write(s)
print('talk.py wishPress lines:', s.count('wishPress'))
print(s[i:j+1+len(line)])
