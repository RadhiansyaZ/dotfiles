# Connect Herdr on Android to Debian WSL

Use this setup when the Windows Herdr desktop app has **Settings → Machines → This computer** set to Debian (WSL), and Tailscale runs on Windows. The desktop app runs on Windows, while Debian runs `herdr-core` (`hc`), the service that owns the live terminals. The [official Herdr Android app](https://play.google.com/store/apps/details?id=dev.herdr.app) reaches that service over SSH. It cannot attach to sessions from the separate Herdr terminal UI (`herdr`).

```mermaid
flowchart LR
    Phone[Herdr on Android] -->|SSH over Tailscale| Serve[Tailscale Serve on Windows]
    Serve -->|127.0.0.1:22| SSH[OpenSSH in Debian WSL]
    SSH --> Core[herdr-core in Debian WSL]
    Desktop[Herdr desktop on Windows] --> Core
```

## Set up and verify

1. **Start SSH in Debian WSL.** Use the same Debian user that runs Herdr's terminals. Save the exact username from `whoami`, including capitalization.

   ```sh
   sudo apt update
   sudo apt install openssh-server
   sudo systemctl enable --now ssh
   systemctl is-active ssh
   whoami
   ```

2. **Verify from Windows before enabling forwarding.** In PowerShell, substitute your Debian username. This test disables public-key authentication for this connection so you can check whether the Debian password works. If your server only allows keys, omit the option and use a working key; choose **Add the key yourself** on Android.

   ```powershell
   ssh -o PubkeyAuthentication=no <debian-user>@127.0.0.1 whoami
   ```

   The output should be your Debian username. If SSH warns that the host key changed, compare the presented fingerprint with `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` run directly in Debian. If they match, `ssh-keygen -R 127.0.0.1` in PowerShell removes the stale entry for that address. Retry and accept the verified fingerprint. If the fingerprints differ, stop and check which SSH server Windows reached.

3. **Publish the SSH port inside your Tailscale network.** Use an elevated Windows PowerShell session. There is no Windows tray setting to configure for this step.

   ```powershell
   tailscale serve --bg --tcp=22 tcp://127.0.0.1:22
   tailscale serve status
   tailscale ip -4
   ```

   The status should show a TCP forward to `127.0.0.1:22`. If port `22` on the Tailscale side is in use, substitute `--tcp=2222` and leave the destination unchanged. Use Serve for private Tailscale access and restrict SSH to the devices or users that need it. Avoid public exposure through Funnel or router forwarding.

4. **Connect from Android.** Connect Tailscale on the phone to the same network. In Herdr, choose **Connect a machine** and enter the Windows Tailscale IP. Port `22` is the default; append `:2222` if you chose that port. Enter the Debian username exactly as `whoami` printed it. Choose **Sign in once** if password login worked in step 2, or **Add the key yourself** to install the phone's public key in `~/.ssh/authorized_keys` for that Debian user. Open **Spaces** and check that the desktop's existing terminal appears.

## Troubleshooting and reflection

The useful diagnostic was to verify each connection separately. A successful SSH test from PowerShell confirmed Windows could reach Debian and the password worked. The phone depended on a separate check: `tailscale serve status` initially showed `No serve config`. After enabling Serve, the SSH log showed that the phone reached Debian and that Debian rejected the lowercase spelling of a mixed-case username. Copying the exact spelling from `whoami` resolved sign-in.

If Herdr still reports a sign-in failure, run `journalctl -fu ssh.service` in Debian while retrying once:

| SSH log | What to check |
| --- | --- |
| No new entry | Check the Android Tailscale connection, the Windows Tailscale IP and port in Herdr, and `tailscale serve status`. |
| `Invalid user` | Copy the exact Debian username from `whoami`. SSH key setup still requires the correct username. |
| `Failed password` for the correct user | Check the Debian password or use **Add the key yourself**. Keep password authentication disabled if your server is configured for keys only. |
| `Accepted password` but Herdr still fails | Try **Add the key yourself** to bypass automatic key setup. If Herdr connects but shows no terminals, compare `hc ls` from an SSH login with `hc ls` in a desktop Herdr terminal. |

Next time, check the forward and read the SSH log before retrying credentials. That separates a network problem from an authentication problem without changing SSH settings.

References: [Herdr mobile](https://herdr.dev/mobile/) · [Tailscale Serve TCP forwarding](https://tailscale.com/docs/reference/tailscale-cli/serve#use-a-tcp-forwarder) · [Microsoft WSL networking](https://learn.microsoft.com/en-us/windows/wsl/networking)
