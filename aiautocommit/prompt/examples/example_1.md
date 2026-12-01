<example>
<diff>
diff --git c/.tmux-shell.sh i/.tmux-shell.sh
index a34433f..01d2e9f 100755
--- c/.tmux-shell.sh
+++ i/.tmux-shell.sh
@@ -14,8 +14,8 @@ while [[ $counter -lt 20 ]]; do
   session="${session_uid}-${counter}"
 
   # if the session doesn't exist, create it
-  if ! tmux has-session -t "$session" 2>/dev/null; then
-    tmux new -ADs "$session"
+  if ! /opt/homebrew/bin/tmux has-session -t "$session" 2>/dev/null; then
+    /opt/homebrew/bin/tmux new -ADs "$session"
     break
   fi
</diff>
<diffAnalysis>
- short diff
- omit body
- primary change: fix tmux session creation when tmux is only available via its full path
</diffAnalysis>
<commitMessage>
fix: use absolute binary path for session startup
</commitMessage>
</example>
