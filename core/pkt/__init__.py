"""Packet engine shared by any mode that works with captures (SOC's Packet Lab, the campaign): frame builders and libpcap
output (net), the dissector (dissect), Wireshark display filters (dfilter, fields) and Wireshark-style analysis (analyze).
Stateless: nothing here reads or writes a save - each mode keeps its own captures and progress."""
