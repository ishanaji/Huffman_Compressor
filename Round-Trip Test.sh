cd /home/claude && for f in samples/english_prose.txt samples/source_code.py samples/
log_file.log samples/structured_data.json samples/random_high_entropy.txt; do
  python3 huffman_compressor.py decompress "${f}.huff" "${f}.restored"
  if diff -q "$f" "${f}.restored" > /dev/null; then
    echo "$f : OK (lossless)"
  else
    echo "$f : MISMATCH"
  fi
done