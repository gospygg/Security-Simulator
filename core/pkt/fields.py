"""The display-filter fields Packet Lab understands. Names, types and meanings match Wireshark's, so every filter here
works the same in the real tool. Types: proto, bool, uint, time, ipv4, ether, string, bytes."""

PROTOCOLS = {
    "frame": "Every packet (the raw frame)", "eth": "Ethernet II", "arp": "Address Resolution Protocol", "ip": "Internet Protocol v4",
    "icmp": "Internet Control Message Protocol (ping, unreachable)", "tcp": "Transmission Control Protocol", "udp": "User Datagram Protocol",
    "dns": "Domain Name System", "llmnr": "Link-Local Multicast Name Resolution", "dhcp": "Dynamic Host Configuration Protocol",
    "ntp": "Network Time Protocol", "http": "Hypertext Transfer Protocol", "tls": "Transport Layer Security (HTTPS etc.)",
    "ssh": "Secure Shell", "ftp": "File Transfer Protocol (control channel)", "ftp-data": "FTP data channel (the files themselves)",
    "smtp": "Simple Mail Transfer Protocol", "imf": "Internet Message Format (the email itself)", "telnet": "Telnet",
    "data": "Payload no dissector recognized", "smb2": "Server Message Block v2", "urlencoded-form": "HTML form submitted with POST",
}

F = {
    # frame
    "frame.number": ("uint", "Packet number"), "frame.len": ("uint", "Frame length in bytes"),
    "frame.time_relative": ("time", "Seconds since the first packet"), "frame.time_delta": ("time", "Seconds since the previous packet"),
    "frame.time_epoch": ("time", "Unix time of the packet"), "frame.protocols": ("string", "Protocol stack, e.g. eth:ethertype:ip:tcp:http"),
    # ethernet / arp
    "eth.src": ("ether", "Source MAC"), "eth.dst": ("ether", "Destination MAC"), "eth.addr": ("ether", "Source OR destination MAC"),
    "eth.type": ("uint", "EtherType (0x0800 IPv4, 0x0806 ARP)"), "eth.dst.ig": ("bool", "Group (broadcast/multicast) destination"),
    "arp.opcode": ("uint", "1 = request (who has?), 2 = reply (is at)"), "arp.src.hw_mac": ("ether", "Sender MAC in the ARP message"),
    "arp.src.proto_ipv4": ("ipv4", "Sender IP in the ARP message"), "arp.dst.hw_mac": ("ether", "Target MAC"),
    "arp.dst.proto_ipv4": ("ipv4", "Target IP (the one being asked about)"),
    # ip
    "ip.src": ("ipv4", "Source IP"), "ip.dst": ("ipv4", "Destination IP"), "ip.addr": ("ipv4", "Source OR destination IP"),
    "ip.ttl": ("uint", "Time to live (hops left) - Windows starts at 128, Linux at 64"), "ip.proto": ("uint", "1 ICMP, 6 TCP, 17 UDP"),
    "ip.len": ("uint", "IP total length"), "ip.id": ("uint", "IP identification"), "ip.flags.df": ("bool", "Don't fragment flag"),
    "ip.version": ("uint", "IP version"), "ip.hdr_len": ("uint", "IP header length"),
    # icmp
    "icmp.type": ("uint", "8 echo request, 0 echo reply, 3 unreachable, 11 TTL exceeded"), "icmp.code": ("uint", "ICMP code"),
    "icmp.ident": ("uint", "Echo identifier"), "icmp.seq": ("uint", "Echo sequence number"),
    "icmp.resp_in": ("uint", "Packet number of the reply"), "icmp.resp_to": ("uint", "Packet number of the request"),
    "icmp.no_resp": ("bool", "Echo request that never got a reply"),
    # tcp
    "tcp.srcport": ("uint", "Source port"), "tcp.dstport": ("uint", "Destination port"), "tcp.port": ("uint", "Source OR destination port"),
    "tcp.stream": ("uint", "Conversation index (Follow TCP Stream uses it)"), "tcp.len": ("uint", "Payload bytes in this segment"),
    "tcp.seq": ("uint", "Relative sequence number"), "tcp.ack": ("uint", "Relative acknowledgment number"),
    "tcp.seq_raw": ("uint", "Real sequence number"), "tcp.ack_raw": ("uint", "Real acknowledgment number"),
    "tcp.flags": ("uint", "All flags as a number (0x002 SYN, 0x012 SYN-ACK, 0x004 RST, 0x011 FIN-ACK)"),
    "tcp.flags.syn": ("bool", "SYN flag"), "tcp.flags.ack": ("bool", "ACK flag"), "tcp.flags.fin": ("bool", "FIN flag"),
    "tcp.flags.reset": ("bool", "RST flag"), "tcp.flags.push": ("bool", "PSH flag"), "tcp.flags.urg": ("bool", "URG flag"),
    "tcp.window_size_value": ("uint", "Window field as sent"), "tcp.window_size": ("uint", "Window after scaling"),
    "tcp.hdr_len": ("uint", "TCP header length"), "tcp.payload": ("bytes", "The TCP payload bytes"),
    # udp
    "udp.srcport": ("uint", "Source port"), "udp.dstport": ("uint", "Destination port"), "udp.port": ("uint", "Source OR destination port"),
    "udp.length": ("uint", "UDP length"), "udp.stream": ("uint", "UDP conversation index"),
    # dns
    "dns.id": ("uint", "Transaction ID (pairs a query with its response)"), "dns.flags": ("uint", "DNS flags"),
    "dns.flags.response": ("bool", "0 = query, 1 = response"), "dns.flags.rcode": ("uint", "Reply code: 0 no error, 3 NXDOMAIN (no such name)"),
    "dns.count.queries": ("uint", "Number of questions"), "dns.count.answers": ("uint", "Number of answers"),
    "dns.qry.name": ("string", "The name being looked up"), "dns.qry.name.len": ("uint", "Length of the name looked up"),
    "dns.qry.type": ("uint", "1 A, 28 AAAA, 5 CNAME, 15 MX, 16 TXT, 12 PTR"), "dns.resp.name": ("string", "Name in an answer"),
    "dns.resp.type": ("uint", "Answer record type"), "dns.resp.ttl": ("uint", "Answer TTL"), "dns.a": ("ipv4", "IPv4 address in an A answer"),
    "dns.aaaa": ("string", "IPv6 address in an AAAA answer"), "dns.cname": ("string", "CNAME (alias) target"), "dns.txt": ("string", "TXT record text"),
    "dns.ns": ("string", "Name server"), "dns.mx.mail_exchange": ("string", "Mail server"), "dns.ptr.domain_name": ("string", "Reverse lookup answer"),
    "dns.resp.data": ("bytes", "Raw answer data"),
    # dhcp
    "dhcp.type": ("uint", "1 request (from client), 2 reply (from server)"), "dhcp.id": ("uint", "Transaction ID"),
    "dhcp.ip.client": ("ipv4", "Client IP (ciaddr)"), "dhcp.ip.your": ("ipv4", "Address offered/assigned to the client"),
    "dhcp.ip.server": ("ipv4", "Next server IP"), "dhcp.hw.mac_addr": ("ether", "Client MAC"),
    "dhcp.option.dhcp": ("uint", "1 Discover, 2 Offer, 3 Request, 5 ACK, 6 NAK, 7 Release"),
    "dhcp.option.dhcp_server_id": ("ipv4", "Which DHCP server sent/was chosen"), "dhcp.option.router": ("ipv4", "Default gateway handed out"),
    "dhcp.option.domain_name_server": ("ipv4", "DNS server handed out"), "dhcp.option.hostname": ("string", "Client host name"),
    "dhcp.option.requested_ip_address": ("ipv4", "IP the client asks for"), "dhcp.option.ip_address_lease_time": ("uint", "Lease time (seconds)"),
    "dhcp.option.subnet_mask": ("ipv4", "Subnet mask handed out"),
    "ntp.flags.mode": ("uint", "3 client, 4 server"),
    # http
    "http.request": ("bool", "Is an HTTP request"), "http.response": ("bool", "Is an HTTP response"),
    "http.request.method": ("string", "GET, POST, PUT ..."), "http.request.uri": ("string", "Path and query, e.g. /login.php?id=1"),
    "http.request.uri.query": ("string", "The part after ?"), "http.request.uri.query.parameter": ("string", "One name=value from the query"),
    "http.request.version": ("string", "HTTP version"), "http.request.full_uri": ("string", "Full URL"),
    "http.host": ("string", "Host header (the site)"), "http.user_agent": ("string", "User-Agent header (the client program)"),
    "http.response.code": ("uint", "Status code: 200 OK, 301/302 redirect, 401/403 denied, 404 not found, 500 error"),
    "http.response.phrase": ("string", "Status text"), "http.content_type": ("string", "Content-Type header"),
    "http.content_length": ("uint", "Content-Length"), "http.content_length_header": ("string", "Content-Length header text"),
    "http.server": ("string", "Server header"), "http.cookie": ("string", "Cookie header"), "http.set_cookie": ("string", "Set-Cookie header"),
    "http.authorization": ("string", "Authorization header"), "http.authbasic": ("string", "Decoded Basic credentials user:password"),
    "http.referer": ("string", "Referer header"), "http.location": ("string", "Redirect target"), "http.accept": ("string", "Accept header"),
    "http.connection": ("string", "Connection header"), "http.file_data": ("bytes", "The body (page, file, form data)"),
    "http.request_in": ("uint", "Packet number of the request this answers"), "http.response_for.uri": ("string", "URI this response answers"),
    "urlencoded-form.key": ("string", "Form field name"), "urlencoded-form.value": ("string", "Form field value"),
    # tls
    "tls.handshake": ("bool", "Has a handshake message"), "tls.handshake.type": ("uint", "1 Client Hello, 2 Server Hello, 11 Certificate"),
    "tls.handshake.version": ("uint", "Version in the hello"), "tls.handshake.extensions_server_name": ("string", "SNI - the site name the client asks for"),
    "tls.handshake.ciphersuite": ("uint", "Cipher suite the server chose"), "tls.handshake.cipher_suites_length": ("uint", "Cipher list length"),
    "tls.handshake.extension.type": ("uint", "Extension type numbers"), "tls.record.content_type": ("uint", "20 CCS, 21 Alert, 22 Handshake, 23 App data"),
    "tls.record.opaque_type": ("uint", "TLS 1.3 record type (23)"), "tls.record.version": ("uint", "Record version"),
    "tls.app_data": ("bool", "Encrypted application data"),
    # ssh / ftp / smtp / telnet
    "ssh.protocol": ("string", "SSH version banner"), "ssh.message_code": ("uint", "SSH message type"), "ssh.encrypted_packet": ("bytes", "Encrypted SSH data"),
    "ftp.request": ("bool", "FTP command"), "ftp.response": ("bool", "FTP reply"), "ftp.request.command": ("string", "USER, PASS, RETR, STOR, LIST ..."),
    "ftp.request.arg": ("string", "Command argument (user name, password, file name)"), "ftp.response.code": ("uint", "230 logged in, 530 login failed, 226 transfer done"),
    "ftp.response.arg": ("string", "Reply text"), "ftp-data.command": ("string", "Command that opened this data transfer"), "ftp-data.len": ("uint", "Bytes in this data packet"),
    "smtp.req": ("bool", "SMTP command"), "smtp.response": ("bool", "SMTP reply"), "smtp.req.command": ("string", "EHLO, MAIL, RCPT, DATA ..."),
    "smtp.req.parameter": ("string", "Command parameter"), "smtp.response.code": ("uint", "SMTP reply code"), "smtp.rsp.parameter": ("string", "Reply text"),
    "imf.from": ("string", "From header"), "imf.to": ("string", "To header"), "imf.subject": ("string", "Subject"), "imf.date": ("string", "Date"),
    "imf.reply_to": ("string", "Reply-To"), "imf.message_id": ("string", "Message-ID"), "imf.x_mailer": ("string", "Sending program"),
    "imf.attachment": ("string", "Attachment file name"),
    "telnet.data": ("string", "Telnet text"),
    "data.data": ("bytes", "Raw payload"), "data.len": ("uint", "Raw payload length"),
}


def known(name):
    return name in F or name in PROTOCOLS


def ftype(name):
    if name in PROTOCOLS:
        return "proto"
    return F[name][0]


def describe(name):
    if name in PROTOCOLS:
        return PROTOCOLS[name]
    return F.get(name, ("", ""))[1]


def catalog():
    out = [{"name": k, "type": "protocol", "desc": v} for k, v in PROTOCOLS.items()]
    out += [{"name": k, "type": t, "desc": d} for k, (t, d) in F.items()]
    return out
